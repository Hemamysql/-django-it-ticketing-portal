from django.db import models
from django.conf import settings
from django.utils import timezone


class Category(models.Model):

    name = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    def __str__(self):
        return self.name





class Ticket(models.Model):

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    ]

    STATUS_CHOICES = [
    ('OPEN', 'Open'),
    ('ACKNOWLEDGED', 'Acknowledged'),
    ('IN_PROGRESS', 'In Progress'),
    ('AWAITING_USER_REPLY', 'Awaiting User Response'),
    ('RESOLVED', 'Resolved'),
    ('CLOSED', 'Closed'),
    ('REOPENED', 'Reopened'),
]

    ticket_id = models.CharField(max_length=20, unique=True)
    summary = models.CharField(max_length=300)
    

    description = models.TextField()

    category = models.ForeignKey(Category,on_delete=models.PROTECT)

    priority = models.CharField(max_length=10,choices=PRIORITY_CHOICES,default='MEDIUM')

    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='OPEN')

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='created_tickets')

    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name='assigned_tickets')

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.ticket_id


    def save(self, *args, **kwargs):

        if not self.ticket_id:

            last_ticket = Ticket.objects.order_by('-id').first()

            if last_ticket:
                next_number = last_ticket.id + 1
            else:
                next_number = 1

            self.ticket_id = f"TKT{next_number:04d}"

        super().save(*args, **kwargs)



    
class TicketComment(models.Model):
 
     ticket = models.ForeignKey(Ticket,on_delete=models.CASCADE,related_name='comments')
 
     sender = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
 
     message = models.TextField()
 
     attachment = models.FileField(upload_to='ticket_attachments/',blank=True,null=True)
     created_at = models.DateTimeField(auto_now_add=True)


class TicketStatusHistory(models.Model):

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='status_history'
    )

    old_status = models.CharField(
        max_length=20,
        choices=Ticket.STATUS_CHOICES
    )

    new_status = models.CharField(
        max_length=20,
        choices=Ticket.STATUS_CHOICES
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    changed_at = models.DateTimeField(auto_now_add=True)

    note = models.TextField(blank=True)

    def __str__(self):
        return f"{self.ticket.ticket_id}: {self.old_status} to {self.new_status}"





class SLAPolicy(models.Model):

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    ]

    priority = models.CharField(max_length=20,choices=PRIORITY_CHOICES,unique=True)

    response_time_minutes = models.PositiveIntegerField()

    resolution_time_minutes = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.get_priority_display()} SLA"


class TicketSLA(models.Model):

    ticket = models.OneToOneField('Ticket',on_delete=models.CASCADE,related_name='sla')

    policy = models.ForeignKey(SLAPolicy,on_delete=models.PROTECT)

    response_deadline = models.DateTimeField()

    resolution_deadline = models.DateTimeField()

    acknowledged_at = models.DateTimeField(null=True,blank=True)

    resolved_at = models.DateTimeField(null=True,blank=True)

    response_breached = models.BooleanField(default=False)

    resolution_breached = models.BooleanField(default=False)

    escalated = models.BooleanField(default=False)

    escalated_at = models.DateTimeField(null=True,blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"SLA for {self.ticket.ticket_id}"
