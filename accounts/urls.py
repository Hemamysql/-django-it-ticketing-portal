from django.urls import path
from .views import *

urlpatterns=[
   
    path("login",loginpage,name='login'),
    path('register/', register, name='register'),
    path('admin_dashboard/', admin_dashboard, name='admin_dashboard'),
    path("logout",logoutpage,name='logout'),
    path('adduser/', adduser, name='adduser'),
    path('home/', home, name='home'),
    path('engineer_dashboard/', engineer_dashboard, name='engineer_dashboard'),
    path('manager-dashboard/', manager_dashboard, name='manager_dashboard'),
    path('employee-dashboard/', employee_dashboard, name='employee_dashboard'),
    path('all_tickets/', all_tickets, name='all_tickets'),
    path('ticket/<str:ticket_id>/',ticket_detail,name='ticket_detail'),
    path('manage-users/', manage_users, name='manage_users'),
    path('delete-user/<int:user_id>/',delete_user, name='delete_user'),

    path('edit-user/<int:user_id>/',edit_user, name='edit_user'),
    
    
]