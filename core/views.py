from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend

from .models import Department, Notice, Complaint, StudentProfile
from .serializers import (
    DepartmentSerializer, NoticeSerializer, NoticeCreateSerializer,
    ComplaintSerializer, ComplaintCreateSerializer, 
    ComplaintUpdateSerializer, ComplaintDetailSerializer,
    StudentProfileSerializer
)


class DepartmentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing departments
    Read-only for all authenticated users
    """
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]


class NoticeViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing notices
    - Students can only view notices for their department
    - Admins can create, update, and delete notices
    """
    serializer_class = NoticeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'is_active']
    search_fields = ['title', 'content']
    ordering_fields = ['created_at', 'updated_at']
    
    def get_queryset(self):
        """
        Return notices based on user role:
        - Admin: all notices
        - Student: only notices for their department
        """
        user = self.request.user
        
        if user.is_staff or user.is_superuser:
            return Notice.objects.all()
        
        # Get student's department
        try:
            student_profile = StudentProfile.objects.get(user=user)
            return Notice.objects.filter(
                department=student_profile.department,
                is_active=True
            )
        except StudentProfile.DoesNotExist:
            return Notice.objects.none()
    
    def get_serializer_class(self):
        """
        Use different serializers for create/update vs list/retrieve
        """
        if self.action in ['create', 'update', 'partial_update']:
            return NoticeCreateSerializer
        return NoticeSerializer
    
    def get_permissions(self):
        """
        Only admins can create, update, or delete notices
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [IsAuthenticated()]


class ComplaintViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing complaints
    - Students can create and view their own complaints
    - Admins can view all complaints and update status/reply
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'status', 'is_anonymous']
    search_fields = ['subject', 'message']
    ordering_fields = ['created_at', 'updated_at', 'status']
    
    def get_queryset(self):
        """
        Return complaints based on user role:
        - Admin: all complaints
        - Student: only their own complaints
        """
        user = self.request.user
        
        if user.is_staff or user.is_superuser:
            return Complaint.objects.all()
        
        return Complaint.objects.filter(student=user)
    
    def get_serializer_class(self):
        """
        Use different serializers based on action
        """
        if self.action == 'create':
            return ComplaintCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ComplaintUpdateSerializer
        elif self.action == 'retrieve':
            return ComplaintDetailSerializer
        return ComplaintSerializer
    
    def get_permissions(self):
        """
        Define permissions based on action
        - Create: any authenticated user (student)
        - Update: only admins
        - Delete: only admins
        - List/Retrieve: authenticated users (filtered by role)
        """
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    def retrieve(self, request, *args, **kwargs):
        """
        Override retrieve to show full details to student for their own complaints
        """
        instance = self.get_object()
        
        # Check if user is viewing their own complaint or is admin
        if not (request.user.is_staff or instance.student == request.user):
            return Response(
                {"detail": "You don't have permission to view this complaint."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def reply(self, request, pk=None):
        """
        Custom action for admin to reply to complaints
        POST /api/complaints/{id}/reply/
        Body: {"admin_reply": "...", "status": "solved"}
        """
        complaint = self.get_object()
        serializer = ComplaintUpdateSerializer(
            complaint, 
            data=request.data, 
            context={'request': request},
            partial=True
        )
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "Reply posted successfully",
                "complaint": ComplaintSerializer(complaint).data
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def statistics(self, request):
        """
        Get complaint statistics for admin dashboard
        GET /api/complaints/statistics/
        """
        total = Complaint.objects.count()
        pending = Complaint.objects.filter(status='pending').count()
        in_progress = Complaint.objects.filter(status='in_progress').count()
        solved = Complaint.objects.filter(status='solved').count()
        rejected = Complaint.objects.filter(status='rejected').count()
        
        return Response({
            "total": total,
            "pending": pending,
            "in_progress": in_progress,
            "solved": solved,
            "rejected": rejected
        })


class StudentProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing student profiles
    - Students can view their own profile
    - Admins can view all profiles
    """
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_staff or user.is_superuser:
            return StudentProfile.objects.all()
        
        return StudentProfile.objects.filter(user=user)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Get current user's profile
        GET /api/students/me/
        """
        try:
            profile = StudentProfile.objects.get(user=request.user)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except StudentProfile.DoesNotExist:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND
            )