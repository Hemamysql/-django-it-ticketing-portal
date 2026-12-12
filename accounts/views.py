from django.shortcuts import render,get_object_or_404
from django.shortcuts import HttpResponse,redirect
from django.contrib.auth import authenticate,logout,login
from django.core.mail import send_mail
from django.conf import settings
from .forms import *
from .models import *
from tickets.models import *
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.db.models import Q
from django.core.paginator import Paginator
from tickets.forms import TicketCommentForm
from .forms import UserManageForm


ACTIVE_STATUSES = [
    'OPEN',
    'ACKNOWLEDGED',
    'IN_PROGRESS',
    'AWAITING_USER_REPLY',
    'REOPENED',
]
def loginpage(request):

    if request.method == "POST":

        usern = request.POST.get("usern")
        passw = request.POST.get("passw")

        user = authenticate(
            request,
            username=usern,
            password=passw
        )

        if user:

            login(request, user)

            if user.role == "ADMIN":
                return redirect('admin_dashboard')

            elif user.role == "EMPLOYEE":
                return redirect('employee_dashboard')
            
            elif user.role == 'Support_ENGINEER':
                return redirect('engineer_dashboard')
            
            elif user.role == "MANAGER":
                return redirect('manager_dashboard')

        else:
            return render(request, 'accounts/login.html',
                          {'error': 'Invalid username or password'})

    return render(request, 'accounts/login.html')


def adduser(request):

    if request.method == "POST":

        form = UserForm(request.POST)

        if form.is_valid():

            user = form.save(commit=False)

            
            if user.role == "ADMIN":

                if User.objects.filter(role="ADMIN").exists():

                    return render(request, "accounts/user.html", {
                        'form': form,
                        'error': 'Admin user already exists!'
                    })


            user.save()

            # Redirect based on user role
            return redirect('home')

    else:
        form = UserForm()

    return render(request, "accounts/user.html", {'form': form})





@login_required
def admin_dashboard(request):

    # Allow only Admin
    if request.user.role != 'ADMIN':
        return HttpResponseForbidden("Access Denied")

    # Total users
    total_users = User.objects.count()

    # Users based on roles
    employee_count = User.objects.filter(
        role='EMPLOYEE'
    ).count()

    engineer_count = User.objects.filter(
        role='Support_ENGINEER'
    ).count()

    manager_count = User.objects.filter(
        role='MANAGER'
    ).count()

    # Total tickets
    total_tickets = Ticket.objects.count()

    # Active tickets
    open_tickets = Ticket.objects.filter(
        status__in=ACTIVE_STATUSES
    ).count()

    # Resolved tickets
    resolved_tickets = Ticket.objects.filter(
        status='RESOLVED'
    ).count()

    # Recent tickets
    recent_tickets = Ticket.objects.order_by(
        '-created_at'
    )[:5]

    # Long pending tickets
    long_pending_tickets = Ticket.objects.filter(
        status__in=ACTIVE_STATUSES
    ).order_by('created_at')[:5]

    # Response SLA breached tickets
    response_breached_tickets = TicketSLA.objects.filter(
        response_breached=True
    ).select_related('ticket').order_by('-ticket__created_at')

    # Resolution SLA breached tickets
    resolution_breached_tickets = TicketSLA.objects.filter(
        resolution_breached=True
    ).select_related('ticket').order_by('-ticket__created_at')

    return render(request, 'accounts/admin_dashboard.html', {
        'total_users': total_users,
        'employee_count': employee_count,
        'engineer_count': engineer_count,
        'manager_count': manager_count,
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_tickets': resolved_tickets,
        'recent_tickets': recent_tickets,
        'long_pending_tickets': long_pending_tickets,

        # SLA information
        'response_breached_tickets': response_breached_tickets,
        'resolution_breached_tickets': resolution_breached_tickets,
    })

   

def logoutpage(request):
    logout(request)
    return redirect('login')

def home(request):
    return render(request, 'accounts/home.html')

def register(request):

    if request.method == "POST":

        form = UserForm(request.POST)

        if form.is_valid():

            user = form.save()

            login(request, user)

            return redirect('home')

    else:
        form = UserForm()

    return render(request, 'accounts/register.html', {'form': form})

# @login_required
def engineer_dashboard(request):

    assigned_tickets = Ticket.objects.filter(
        assigned_to=request.user
    )

    total_tickets = assigned_tickets.count()

    open_tickets = assigned_tickets.filter(
        status__in=ACTIVE_STATUSES
    ).count()

    resolved_tickets = assigned_tickets.filter(
        status='RESOLVED'
    ).count()

    recent_tickets = assigned_tickets.order_by(
        '-created_at'
    )[:5]



    return render(request, 'accounts/engineer_dashboard.html', {
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_tickets': resolved_tickets,
         'recent_tickets': recent_tickets
    })






def employee_dashboard(request):
    my_tickets = Ticket.objects.filter(
        created_by=request.user
    )

    # Total tickets
    total_tickets = my_tickets.count()

    # Active tickets
    open_tickets = my_tickets.filter(
        status__in=ACTIVE_STATUSES
    ).count()

    # Resolved tickets
    resolved_tickets = my_tickets.filter(
        status='RESOLVED'
    ).count()

    # Latest 5 tickets
    recent_tickets = my_tickets.order_by(
        '-created_at'
    )[:5]

    return render(request, 'accounts/employee_dashboard.html', {
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_tickets': resolved_tickets,
        'recent_tickets': recent_tickets,
    })


@login_required
def manager_dashboard(request):

    # All tickets
    manager_tickets = Ticket.objects.all()

    # Total tickets
    total_tickets = manager_tickets.count()

    # Active tickets
    open_tickets = manager_tickets.filter(
        status__in=ACTIVE_STATUSES
    ).count()

    # Resolved tickets
    resolved_tickets = manager_tickets.filter(
        status='RESOLVED'
    ).count()

    # Latest 5 tickets
    recent_tickets = manager_tickets.order_by(
        '-created_at'
    )[:5]

    # Response SLA breached tickets
    response_breached_tickets = TicketSLA.objects.filter(
        response_breached=True
    ).select_related('ticket').order_by('-ticket__created_at')

    # Resolution SLA breached tickets
    resolution_breached_tickets = TicketSLA.objects.filter(
        resolution_breached=True
    ).select_related('ticket').order_by('-ticket__created_at')

    return render(request, 'accounts/manager_dashboard.html', {
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_tickets': resolved_tickets,
        'recent_tickets': recent_tickets,

        # SLA information
        'response_breached_tickets': response_breached_tickets,
        'resolution_breached_tickets': resolution_breached_tickets,
    })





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

        # Manager: tickets belonging to their department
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

    return render(request, 'accounts/all_tickets.html', {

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

        ticket = get_object_or_404(
            Ticket,
            ticket_id=ticket_id
        )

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
        'accounts/ticket_detail.html',
        {
            'ticket': ticket,

            'comment_form': form,

            'comments': comments,

            'status_history': status_history,

            'allowed_statuses': allowed_statuses,
        }
    )


# Check whether the logged-in user is Admin




# 1. Display all users


def manage_users(request):

    users = User.objects.select_related(
        'department'
    ).order_by('username')

    # Search users

    search = request.GET.get('search', '')

    if search:
        users = users.filter(
            username__icontains=search
        ) | users.filter(
            first_name__icontains=search
        ) | users.filter(
            last_name__icontains=search
        ) | users.filter(
            employee_id__icontains=search
        )

    # Filter by role

    selected_role = request.GET.get('role', '')

    if selected_role:
        users = users.filter(role=selected_role)

    context = {
        'users': users,
        'search': search,
        'selected_role': selected_role,
        'role_choices': User.ROLE_CHOICES,
    }

    return render(
        request,
        'accounts/manage_users.html',
        context
    )


# 2. Edit user details

def edit_user(request, user_id):

    user_obj = get_object_or_404(User, id=user_id)

  

    if request.method == 'POST':

        form = UserManageForm(
            request.POST,
            instance=user_obj
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "User details updated successfully!"
            )

            return redirect('manage_users')

    else:

        form = UserManageForm(instance=user_obj)

    return render(
        request,
        'accounts/edit_user.html',
        {
            'form': form,
            'user_obj': user_obj
        }
    )



  
@login_required
def delete_user(request, user_id):

    # Get the particular user using the ID
    user_obj = get_object_or_404(User, id=user_id)

    if request.method == 'POST':

      
        username = user_obj.username

       
        user_obj.delete()

        messages.success(
            request,
            f"User {username} deleted successfully!"
        )

        # Return to Manage Users page
        return redirect('manage_users')

    return render(
        request,
        'accounts/manage_user.html',
        {'user_obj': user_obj}
    )

