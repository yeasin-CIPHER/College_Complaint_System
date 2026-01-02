from rest_framework import serializers
from .models import Department, Notice, Complaint, StudentProfile
from django.contrib.auth.models import User


class DepartmentSerializer(serializers.ModelSerializer):
    """
    Serializer for Department model
    """
    class Meta:
        model = Department
        fields = ['id', 'name', 'code', 'description', 'created_at']
        read_only_fields = ['id', 'created_at']


class UserSerializer(serializers.ModelSerializer):
    """
    Basic User information serializer
    """
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'full_name']
        read_only_fields = ['id', 'username']
    
    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class StudentProfileSerializer(serializers.ModelSerializer):
    """
    Student profile with user information
    """
    user = UserSerializer(read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    
    class Meta:
        model = StudentProfile
        fields = [
            'id', 'user', 'student_id', 'department', 
            'department_name', 'phone', 'semester', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class NoticeSerializer(serializers.ModelSerializer):
    """
    Notice serializer with department and author information
    """
    department_name = serializers.CharField(source='department.name', read_only=True)
    department_code = serializers.CharField(source='department.code', read_only=True)
    posted_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Notice
        fields = [
            'id', 'title', 'content', 'department', 'department_name',
            'department_code', 'posted_by', 'posted_by_name', 
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'posted_by', 'created_at', 'updated_at']
    
    def get_posted_by_name(self, obj):
        if obj.posted_by:
            return obj.posted_by.get_full_name() or obj.posted_by.username
        return "System"


class NoticeCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating notices
    """
    class Meta:
        model = Notice
        fields = ['title', 'content', 'department', 'is_active']
    
    def create(self, validated_data):
        # Automatically set posted_by to current user
        validated_data['posted_by'] = self.context['request'].user
        return super().create(validated_data)


class ComplaintSerializer(serializers.ModelSerializer):
    """
    Complaint serializer with display name logic for anonymous complaints
    """
    department_name = serializers.CharField(source='department.name', read_only=True)
    student_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    replied_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Complaint
        fields = [
            'id', 'student', 'student_name', 'department', 'department_name',
            'subject', 'message', 'is_anonymous', 'status', 'status_display',
            'admin_reply', 'replied_by', 'replied_by_name', 
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'student', 'status', 'admin_reply', 
            'replied_by', 'created_at', 'updated_at'
        ]
    
    def get_student_name(self, obj):
        return obj.get_display_name()
    
    def get_replied_by_name(self, obj):
        if obj.replied_by:
            return obj.replied_by.get_full_name() or obj.replied_by.username
        return None


class ComplaintCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating complaints
    """
    class Meta:
        model = Complaint
        fields = ['department', 'subject', 'message', 'is_anonymous']
    
    def create(self, validated_data):
        # Automatically set student to current user
        validated_data['student'] = self.context['request'].user
        return super().create(validated_data)


class ComplaintUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for admin to update complaint status and reply
    Only admin can update status and add reply
    """
    class Meta:
        model = Complaint
        fields = ['status', 'admin_reply']
    
    def update(self, instance, validated_data):
        # Set replied_by to current admin user
        instance.replied_by = self.context['request'].user
        instance.status = validated_data.get('status', instance.status)
        instance.admin_reply = validated_data.get('admin_reply', instance.admin_reply)
        instance.save()
        return instance


class ComplaintDetailSerializer(serializers.ModelSerializer):
    """
    Detailed complaint information for student's own complaints
    Shows actual student info even for anonymous complaints to the owner
    """
    department_name = serializers.CharField(source='department.name', read_only=True)
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_email = serializers.EmailField(source='student.email', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    replied_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Complaint
        fields = [
            'id', 'student_name', 'student_email', 'department', 
            'department_name', 'subject', 'message', 'is_anonymous',
            'status', 'status_display', 'admin_reply', 'replied_by_name',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields  # All fields are read-only for detail view
    
    def get_replied_by_name(self, obj):
        if obj.replied_by:
            return obj.replied_by.get_full_name() or obj.replied_by.username
        return None