from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth.models import User
from .models import Department, Notice, Complaint, StudentProfile


def home(request):
    """Landing page"""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    return render(request, 'home.html')


def login_view(request):
    """User login"""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            return redirect('core:dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'login.html')


def register_view(request):
    """Student registration"""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        student_id = request.POST.get('student_id')
        department_id = request.POST.get('department')
        phone = request.POST.get('phone')
        semester = request.POST.get('semester')
        
        # Validation
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        elif StudentProfile.objects.filter(student_id=student_id).exists():
            messages.error(request, 'Student ID already registered.')
        else:
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Create student profile
            department = Department.objects.get(id=department_id)
            StudentProfile.objects.create(
                user=user,
                student_id=student_id,
                department=department,
                phone=phone,
                semester=semester
            )
            
            messages.success(request, 'Registration successful! Please login.')
            return redirect('core:login')
    
    departments = Department.objects.all()
    return render(request, 'register.html', {'departments': departments})


@login_required
def logout_view(request):
    """User logout"""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('core:login')


@login_required
def dashboard(request):
    """Main dashboard - redirects based on user role"""
    if request.user.is_staff or request.user.is_superuser:
        return redirect('core:admin_dashboard')
    return redirect('core:student_notices')


# Student Views

@login_required
def student_notices(request):
    """Student notices page"""
    try:
        profile = StudentProfile.objects.get(user=request.user)
        notices = Notice.objects.filter(
            department=profile.department,
            is_active=True
        ).order_by('-created_at')
    except StudentProfile.DoesNotExist:
        notices = []
        messages.warning(request, 'Please complete your student profile.')
    
    return render(request, 'student/notices.html', {'notices': notices})


@login_required
def student_complaints(request):
    """Student complaints page"""
    complaints = Complaint.objects.filter(
        student=request.user
    ).order_by('-created_at')
    
    return render(request, 'student/complaints.html', {'complaints': complaints})


@login_required
def create_complaint(request):
    """Create new complaint"""
    if request.method == 'POST':
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        department_id = request.POST.get('department')
        is_anonymous = request.POST.get('is_anonymous') == 'on'
        
        department = Department.objects.get(id=department_id)
        
        Complaint.objects.create(
            student=request.user,
            department=department,
            subject=subject,
            message=message,
            is_anonymous=is_anonymous
        )
        
        messages.success(request, 'Your complaint has been submitted successfully.')
        return redirect('core:student_complaints')
    
    departments = Department.objects.all()
    return render(request, 'student/create_complaint.html', {'departments': departments})


# Admin Views

def is_admin(user):
    """Check if user is admin"""
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """Admin dashboard with statistics"""
    total_notices = Notice.objects.count()
    total_complaints = Complaint.objects.count()
    pending_complaints = Complaint.objects.filter(status='pending').count()
    solved_complaints = Complaint.objects.filter(status='solved').count()
    total_students = StudentProfile.objects.count()
    total_departments = Department.objects.count()
    
    recent_complaints = Complaint.objects.order_by('-created_at')[:5]
    recent_notices = Notice.objects.order_by('-created_at')[:5]
    
    context = {
        'total_notices': total_notices,
        'total_complaints': total_complaints,
        'pending_complaints': pending_complaints,
        'solved_complaints': solved_complaints,
        'total_students': total_students,
        'total_departments': total_departments,
        'recent_complaints': recent_complaints,
        'recent_notices': recent_notices,
    }
    
    return render(request, 'admin/dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def admin_notices(request):
    """Admin notices management"""
    notices = Notice.objects.all().order_by('-created_at')
    return render(request, 'admin/notices.html', {'notices': notices})


@login_required
@user_passes_test(is_admin)
def create_notice(request):
    """Create new notice"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        department_id = request.POST.get('department')
        is_active = request.POST.get('is_active') == 'on'
        
        department = Department.objects.get(id=department_id)
        
        Notice.objects.create(
            title=title,
            content=content,
            department=department,
            posted_by=request.user,
            is_active=is_active
        )
        
        messages.success(request, 'Notice posted successfully!')
        return redirect('core:admin_notices')
    
    departments = Department.objects.all()
    return render(request, 'admin/create_notice.html', {'departments': departments})


@login_required
@user_passes_test(is_admin)
def admin_complaints(request):
    """Admin complaints management"""
    # Handle complaint updates
    if request.method == 'POST':
        complaint_id = request.POST.get('complaint_id')
        status_value = request.POST.get('status')
        admin_reply = request.POST.get('admin_reply')
        
        complaint = Complaint.objects.get(id=complaint_id)
        complaint.status = status_value
        complaint.admin_reply = admin_reply
        complaint.replied_by = request.user
        complaint.save()
        
        messages.success(request, 'Complaint updated successfully!')
        return redirect('core:admin_complaints')
    
    # Filter complaints
    status_filter = request.GET.get('status', '')
    department_filter = request.GET.get('department', '')
    
    complaints = Complaint.objects.all()
    
    if status_filter:
        complaints = complaints.filter(status=status_filter)
    if department_filter:
        complaints = complaints.filter(department_id=department_filter)
    
    complaints = complaints.order_by('-created_at')
    departments = Department.objects.all()
    
    context = {
        'complaints': complaints,
        'departments': departments,
        'status_filter': status_filter,
        'department_filter': department_filter,
    }
    
    return render(request, 'admin/complaints.html', context)