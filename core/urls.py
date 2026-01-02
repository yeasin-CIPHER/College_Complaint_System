
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views, frontend_views

# API Router
router = DefaultRouter()
router.register(r'departments', views.DepartmentViewSet, basename='department')
router.register(r'notices', views.NoticeViewSet, basename='notice')
router.register(r'complaints', views.ComplaintViewSet, basename='complaint')
router.register(r'students', views.StudentProfileViewSet, basename='student')

app_name = 'core'

urlpatterns = [
    # API URLs
    path('api/', include(router.urls)),
    
    # Frontend URLs
    path('', frontend_views.home, name='home'),
    path('login/', frontend_views.login_view, name='login'),
    path('logout/', frontend_views.logout_view, name='logout'),
    path('register/', frontend_views.register_view, name='register'),
    path('dashboard/', frontend_views.dashboard, name='dashboard'),
    
    # Student URLs
    path('student/notices/', frontend_views.student_notices, name='student_notices'),
    path('student/complaints/', frontend_views.student_complaints, name='student_complaints'),
    path('student/complaints/create/', frontend_views.create_complaint, name='create_complaint'),
    
    # Admin URLs
    # path('admin-dashboard/', frontend_views.admin_dashboard, name='admin_dashboard'),
    # path('admin/notices/', frontend_views.admin_notices, name='admin_notices'),
    # path('admin/notices/create/', frontend_views.create_notice, name='create_notice'),
    # path('admin/complaints/', frontend_views.admin_complaints, name='admin_complaints'),
    path('staff/dashboard/', frontend_views.admin_dashboard, name='admin_dashboard'),
    path('staff/notices/', frontend_views.admin_notices, name='admin_notices'),
    path('staff/notices/create/', frontend_views.create_notice, name='create_notice'),
    path('staff/complaints/', frontend_views.admin_complaints, name='admin_complaints'),
    
]
