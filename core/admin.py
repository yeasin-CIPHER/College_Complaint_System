from django.contrib import admin

from .models import Department, StudentProfile, Notice, Complaint

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'created_at']
    search_fields = ['name', 'code']

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['student_id', 'user', 'department', 'semester']
    list_filter = ['department', 'semester']
    search_fields = ['student_id', 'user__username', 'user__email']

@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ['title', 'department', 'posted_by', 'is_active', 'created_at']
    list_filter = ['department', 'is_active', 'created_at']
    search_fields = ['title', 'content']

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ['subject', 'student', 'department', 'status', 'is_anonymous', 'created_at']
    list_filter = ['status', 'department', 'is_anonymous', 'created_at']
    search_fields = ['subject', 'message']
    readonly_fields = ['created_at', 'updated_at']