from django.urls import path
from .views import *

urlpatterns=[
     path('create/',create_ticket, name='create_ticket'),
     path('all_tickets/', all_tickets, name='all_tickets'),
     path('ticket/<str:ticket_id>/',ticket_detail,name='ticket_detail'),
     path('reports/', reports_view, name='reports'),
      path('downloads/',download_reports_view,name='download_reports'),
    
    
    
    
    ]