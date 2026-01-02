from django.db import models

from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings

class Department(models.Model):
    """
    Department model - represents academic departments
    e.g., Computer Science, Electrical Engineering
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Department Name"
    )
    code = models.CharField(
        max_length=10,
        unique=True,
        verbose_name="Department Code",
        help_text="Short code like CSE, EEE, etc."
    )
    description = models.TextField(
        blank=True,
        verbose_name="Description"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Department"
        verbose_name_plural = "Departments"
        ordering = ['name']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class StudentProfile(models.Model):
    """
    Extended profile for students
    Links to Django's built-in User model
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile'
    )
    student_id = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Student ID"
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        related_name='students',
        verbose_name="Department"
    )
    phone = models.CharField(
        max_length=15,
        blank=True,
        verbose_name="Phone Number"
    )
    semester = models.IntegerField(
        default=1,
        verbose_name="Current Semester"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Student Profile"
        verbose_name_plural = "Student Profiles"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student_id} - {self.user.get_full_name() or self.user.username}"


class Notice(models.Model):
    """
    Notice model - for department-wise announcements
    """
    title = models.CharField(
        max_length=200,
        verbose_name="Notice Title"
    )
    content = models.TextField(
        verbose_name="Notice Content"
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='notices',
        verbose_name="Target Department",
        help_text="Department to which this notice applies"
    )
    posted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='posted_notices',
        verbose_name="Posted By"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Active Status"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Created At"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Updated At"
    )
    
    class Meta:
        verbose_name = "Notice"
        verbose_name_plural = "Notices"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.department.code}"
    
    def save(self, *args, **kwargs):
        """
        Override save method to send email notifications
        when a new notice is created
        """
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Send email notifications for new notices
        if is_new and self.is_active:
            self.send_email_notifications()
    
    def send_email_notifications(self):
        """
        Send email to all students in the department
        """
        # Get all students from this department
        students = StudentProfile.objects.filter(
            department=self.department
        ).select_related('user')
        
        # Collect email addresses
        recipient_list = [
            student.user.email 
            for student in students 
            if student.user.email
        ]
        
        if recipient_list:
            subject = f"New Notice: {self.title}"
            message = f"""
Dear Student,

A new notice has been posted for {self.department.name}:

Title: {self.title}

{self.content}

Posted on: {self.created_at.strftime('%B %d, %Y at %I:%M %p')}

Please check the college portal for more details.

Best regards,
College Administration
            """
            
            try:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=recipient_list,
                    fail_silently=False,
                )
            except Exception as e:
                print(f"Error sending emails: {e}")


class Complaint(models.Model):
    """
    Complaint model - for student complaints and grievances
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('solved', 'Solved'),
        ('rejected', 'Rejected'),
    ]
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='complaints',
        verbose_name="Student"
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='complaints',
        verbose_name="Related Department"
    )
    subject = models.CharField(
        max_length=200,
        verbose_name="Complaint Subject"
    )
    message = models.TextField(
        verbose_name="Complaint Details"
    )
    is_anonymous = models.BooleanField(
        default=False,
        verbose_name="Submit Anonymously",
        help_text="If checked, your identity will be hidden from public view"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Status"
    )
    admin_reply = models.TextField(
        blank=True,
        verbose_name="Admin Reply"
    )
    replied_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replied_complaints',
        verbose_name="Replied By"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Submitted At"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Last Updated"
    )
    
    class Meta:
        verbose_name = "Complaint"
        verbose_name_plural = "Complaints"
        ordering = ['-created_at']
    
    def __str__(self):
        status_display = self.get_status_display()
        if self.is_anonymous:
            return f"Anonymous - {self.subject} ({status_display})"
        return f"{self.student.username} - {self.subject} ({status_display})"
    
    def get_display_name(self):
        """
        Returns student name or 'Anonymous' based on is_anonymous flag
        """
        if self.is_anonymous:
            return "Anonymous"
        return self.student.get_full_name() or self.student.username