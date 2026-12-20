from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.http import HttpResponse
from django.db.models import Count
import csv
from accounts.models import *
from django.conf import settings
from .forms import *
from .models import *
from django.utils.dateparse import parse_date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.db.models import Q
from django.core.paginator import Paginator
from tickets.forms import TicketCommentForm
from django.contrib import messages
from datetime import timedelta
from django.utils import timezone




ACTIVE_STATUSES = [
    'OPEN',
    'ACKNOWLEDGED',
    'IN_PROGRESS',
    'AWAITING_USER_REPLY',
    'REOPENED',
]



@login_required
def create_ticket(request):

    if request.method == "POST":

        form = TicketForm(request.POST)

        if form.is_valid():

            ticket = form.save(commit=False)

            
            ticket.created_by = request.user

           
            if not ticket.assigned_to:

               
                engineers = User.objects.filter(
                    role='Support_ENGINEER',
                    is_active=True
                )

                
                selected_engineer = None
                minimum_tickets = None

                for engineer in engineers:

                    active_count = Ticket.objects.filter(
                        assigned_to=engineer,
                        status__in=[
                            'OPEN',
                            'ACKNOWLEDGED',
                            'IN_PROGRESS',
                            'AWAITING_USER'
                        ]
                    ).count()

                    if minimum_tickets is None or active_count < minimum_tickets:
                        minimum_tickets = active_count
                        selected_engineer = engineer

                # Assign the selected engineer
                ticket.assigned_to = selected_engineer

            # Save the ticket
            ticket.save()
            policy = SLAPolicy.objects.get(
                priority=ticket.priority
            )

            # Get ticket creation time
            created_time = ticket.created_at

            # Calculate response deadline
            response_deadline = created_time + timedelta(
                minutes=policy.response_time_minutes
            )

            # Calculate resolution deadline
            resolution_deadline = created_time + timedelta(
                minutes=policy.resolution_time_minutes
            )

            # Create TicketSLA record
            TicketSLA.objects.create(

                ticket=ticket,

                policy=policy,

                response_deadline=response_deadline,

                resolution_deadline=resolution_deadline

            )




            messages.success(
                request,
                f"Ticket created successfully! Your ticket number is {ticket.ticket_id}"
            )


            return redirect('create_ticket')

    else:
        form = TicketForm()

    return render(request, 'tickets/create_ticket.html', {
        'form': form
    })

# Create your views here.
@login_required
def all_tickets(request):

    scope = request.GET.get('scope', 'all')

    # All Tickets page: Admin and Manager only
    if scope == 'all':

        if request.user.role not in ['ADMIN', 'MANAGER']:
            return HttpResponseForbidden("Access Denied")

        tickets = Ticket.objects.all()
        page_title = 'All Tickets'

    else:

        # Employee: tickets created by them
        if request.user.role == 'EMPLOYEE':

            tickets = Ticket.objects.filter(
                created_by=request.user
            )
            page_title = 'My Tickets'

        # Support Engineer: tickets assigned to them
        elif request.user.role == 'Support_ENGINEER':

            tickets = Ticket.objects.filter(
                assigned_to=request.user
            )
            page_title = 'Assigned Tickets'

        
        elif request.user.role == 'MANAGER':

                
            tickets = Ticket.objects.all()

            page_title = 'All Tickets'

        # Admin: all tickets
        elif request.user.role == 'ADMIN':

            tickets = Ticket.objects.all()
            page_title = 'All Tickets'

        else:
            return HttpResponseForbidden("Access Denied")

        # Active tickets
        if scope == 'active':

            tickets = tickets.filter(
                status__in=ACTIVE_STATUSES
            )

            page_title = 'Active Tickets'

        # Resolved tickets
        elif scope == 'resolved':

            tickets = tickets.filter(
                status='RESOLVED'
            )

            page_title = 'Resolved Tickets'

        elif scope != 'dashboard':

            return HttpResponseForbidden("Invalid Request")

    # Search
    search_query = request.GET.get('search', '').strip()

    if search_query:

        tickets = tickets.filter(
            Q(ticket_id__icontains=search_query) |
            Q(summary__icontains=search_query) |
            Q(created_by__username__icontains=search_query) |
            Q(assigned_to__username__icontains=search_query)
        )

    # Status filter
    status_filter = request.GET.get('status', '')

    if status_filter in dict(Ticket.STATUS_CHOICES):

        tickets = tickets.filter(
            status=status_filter
        )

    # Priority filter
    priority_filter = request.GET.get('priority', '')

    if priority_filter in dict(Ticket.PRIORITY_CHOICES):

        tickets = tickets.filter(
            priority=priority_filter
        )

    # Pagination
    paginator = Paginator(
        tickets.order_by('-created_at'), 10
    )

    page_obj = paginator.get_page(
        request.GET.get('page')
    )

    return render(request, 'tickets/all_tickets.html', {

        'page_obj': page_obj,
        'page_title': page_title,
        'scope': scope,
        'search_query': search_query,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'status_choices': Ticket.STATUS_CHOICES,
        'priority_choices': Ticket.PRIORITY_CHOICES,

    })


    # 1. Check whether the user can access this ticket

@login_required
def ticket_detail(request, ticket_id):

    # 1. Check whether the user can access this ticket

    if request.user.role in ['ADMIN', 'MANAGER']:

        ticket = get_object_or_404(Ticket,ticket_id=ticket_id)

    elif request.user.role == 'EMPLOYEE':

        ticket = get_object_or_404(
            Ticket,
            ticket_id=ticket_id,
            created_by=request.user
        )

    elif request.user.role == 'Support_ENGINEER':

        ticket = get_object_or_404(
            Ticket,
            ticket_id=ticket_id,
            assigned_to=request.user
        )

    else:
        return HttpResponseForbidden("Access Denied")


    # 2. Determine allowed status transitions

    allowed_statuses = []

    if request.user.role in ['ADMIN', 'MANAGER']:

        allowed_statuses = [
            choice[0] for choice in Ticket.STATUS_CHOICES
        ]

    elif request.user.role == 'Support_ENGINEER':

        status_transitions = {
            'OPEN': ['ACKNOWLEDGED'],
            'ACKNOWLEDGED': ['IN_PROGRESS'],
            'IN_PROGRESS': [
                'AWAITING_USER_REPLY',
                'RESOLVED'
            ],
            'AWAITING_USER_REPLY': ['IN_PROGRESS'],
            'REOPENED': ['ACKNOWLEDGED'],
        }

        allowed_statuses = status_transitions.get(
            ticket.status,
            []
        )

    elif request.user.role == 'EMPLOYEE':

        if ticket.status == 'RESOLVED':
            allowed_statuses = ['CLOSED']

        elif ticket.status == 'CLOSED':
            allowed_statuses = ['REOPENED']


    # 3. Handle status update submission

    if request.method == "POST" and request.POST.get('form_type') == 'status':

        new_status = request.POST.get('new_status')

        if new_status in allowed_statuses:

            old_status = ticket.status

            # Get current date and time
            current_time = timezone.now()

            # Get SLA record safely
            try:
                sla = ticket.sla

            except TicketSLA.DoesNotExist:
                sla = None

            # Record first acknowledgement
            if (
                new_status == 'ACKNOWLEDGED'
                and sla
                and not sla.acknowledged_at
            ):

                sla.acknowledged_at = current_time

                # Check response SLA breach
                if current_time > sla.response_deadline:
                    sla.response_breached = True

                sla.save(
                    update_fields=[
                        'acknowledged_at',
                        'response_breached'
                    ]
                )

            if (new_status == 'RESOLVED' and sla and not sla.resolved_at):

    # Store the resolution date and time
                sla.resolved_at = current_time

    # Check whether resolution deadline was missed
                if current_time > sla.resolution_deadline:

                    sla.resolution_breached = True

    # Save resolution SLA details
                sla.save(
                    update_fields=[
                        'resolved_at',
                        'resolution_breached'
                    ]
                )
    

            # Update ticket status
            ticket.status = new_status

            ticket.save(
                update_fields=['status', 'updated_at']
            )

            # Record status history
            TicketStatusHistory.objects.create(
                ticket=ticket,
                old_status=old_status,
                new_status=new_status,
                changed_by=request.user
            )

            messages.success(
                request,
                "Ticket status updated successfully!"
            )

        else:

            messages.error(
                request,
                "You are not allowed to make this status change."
            )

        return redirect(
            'ticket_detail',
            ticket_id=ticket.ticket_id
        )

   



    # 4. Handle comment submission

    if request.method == "POST":

        form = TicketCommentForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            comment = form.save(commit=False)

            comment.ticket = ticket

            comment.sender = request.user

            comment.save()

            messages.success(
                request,
                "Comment added successfully!"
            )

            return redirect(
                'ticket_detail',
                ticket_id=ticket.ticket_id
            )

    else:

        form = TicketCommentForm()


    # 5. Retrieve all comments

    comments = ticket.comments.select_related(
        'sender'
    ).order_by('created_at')


    # 6. Retrieve status history

    status_history = ticket.status_history.select_related(
        'changed_by'
    ).order_by('-changed_at')


    # 7. Display Ticket Detail page

    return render(
        request,
        'tickets/ticket_detail.html',
        {
            'ticket': ticket,

            'comment_form': form,

            'comments': comments,

            'status_history': status_history,

            'allowed_statuses': allowed_statuses,
        }
    )


@login_required
def reports_view(request):

    # 1. Get tickets based on logged-in user's role

    if request.user.role in ['ADMIN', 'MANAGER']:

        tickets = Ticket.objects.all()

    elif request.user.role == 'Support_ENGINEER':

        tickets = Ticket.objects.filter(
            assigned_to=request.user
        )

    elif request.user.role == 'EMPLOYEE':

        tickets = Ticket.objects.filter(
            created_by=request.user
        )

    else:
        return HttpResponseForbidden("Access Denied")

    # 2. Calculate summary counts

    total_tickets = tickets.count()

    active_tickets = tickets.filter(
        status__in=ACTIVE_STATUSES
    ).count()

    resolved_tickets = tickets.filter(
        status='RESOLVED'
    ).count()

    closed_tickets = tickets.filter(
        status='CLOSED'
    ).count()

    # 3. Get status-wise ticket counts

    status_counts = tickets.values(
        'status'
    ).annotate(
        total=Count('id')
    ).order_by('status')

    # 4. Get priority-wise ticket counts

    priority_counts = tickets.values(
        'priority'
    ).annotate(
        total=Count('id')
    ).order_by('priority')



        # SLA response breaches
    response_breached_count = TicketSLA.objects.filter(
       
        response_breached=True
    ).count()

    # SLA resolution breaches
    resolution_breached_count = TicketSLA.objects.filter(
      
        resolution_breached=True
    ).count()

    # Escalated tickets
    escalated_count = TicketSLA.objects.filter(
      
        escalated=True
    ).count()

    # 5. Send data to HTML template

    context = {
        'total_tickets': total_tickets,
        'active_tickets': active_tickets,
        'resolved_tickets': resolved_tickets,
        'closed_tickets': closed_tickets,
        'status_counts': status_counts,
        'priority_counts': priority_counts,
        'response_breached_count': response_breached_count,
        'resolution_breached_count': resolution_breached_count,
        'escalated_count': escalated_count,
    }

    return render(
        request,
        'tickets/reports.html',
        context
    )



@login_required
def download_reports_view(request):

    # 1. Get tickets according to the logged-in user's role

    if request.user.role in ['ADMIN', 'MANAGER']:

        tickets = Ticket.objects.all()

    elif request.user.role == 'Support_ENGINEER':

        tickets = Ticket.objects.filter(
            assigned_to=request.user
        )

    elif request.user.role == 'EMPLOYEE':

        tickets = Ticket.objects.filter(
            created_by=request.user
        )

    else:
        return HttpResponseForbidden("Access Denied")


    tickets = tickets.select_related(
        'category',
        'created_by',
        'assigned_to'
    ).order_by('-created_at')

    # 3. Read the selected dates

    from_date = request.GET.get('from_date', '')
    to_date = request.GET.get('to_date', '')

    start_date = parse_date(from_date) if from_date else None
    end_date = parse_date(to_date) if to_date else None

    date_error = ''

    if from_date and not start_date:
        date_error = "Invalid From Date."

    elif to_date and not end_date:
        date_error = "Invalid To Date."

    elif start_date and end_date and start_date > end_date:
        date_error = "From Date cannot be later than To Date."

    # 4. Apply date filters

    if not date_error:

        if start_date:
            tickets = tickets.filter(
                created_at__date__gte=start_date
            )

        if end_date:
            tickets = tickets.filter(
                created_at__date__lte=end_date
            )

    # 5. Download CSV when Download button is clicked

    if request.GET.get('download') == 'csv' and not date_error:

        response = HttpResponse(
            content_type='text/csv'
        )

        response['Content-Disposition'] = (
            'attachment; filename="ticket_report.csv"'
        )

        writer = csv.writer(response)

        # Column headings

        writer.writerow([
            'Ticket ID',
            'Issue Summary',
            'Category',
            'Priority',
            'Status',
            'Created By',
            'Assigned Engineer',
            'Created Date'
        ])

        # Ticket details

        for ticket in tickets:

            writer.writerow([
                ticket.ticket_id,
                ticket.summary,
                ticket.category,
                ticket.priority,
                ticket.status,
                ticket.created_by.username,
                ticket.assigned_to.username if ticket.assigned_to else 'Not Assigned',
                ticket.created_at.strftime('%d-%m-%Y %H:%M')
            ])

        return response

    # 6. Display the ticket list in HTML

    context = {
        'tickets': tickets,
        'from_date': from_date,
        'to_date': to_date,
        'date_error': date_error,
    }

    return render(
        request,
        'tickets/download_reports.html',
        context
    )
