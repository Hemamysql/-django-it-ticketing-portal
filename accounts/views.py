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


    escalated_tickets = TicketSLA.objects.filter(escalated=True).select_related('ticket',
        'ticket__created_by',
        'ticket__assigned_to'
        ).order_by('-escalated_at')

    escalated_count = escalated_tickets.count()
    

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
        'escalated_tickets': escalated_tickets,
        'escalated_count': escalated_count,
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

    escalated_tickets = TicketSLA.objects.filter(escalated=True).select_related('ticket',
    'ticket__created_by',
    'ticket__assigned_to'
    ).order_by('-escalated_at')

    escalated_count = escalated_tickets.count()

    return render(request, 'accounts/manager_dashboard.html', {
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_tickets': resolved_tickets,
        'recent_tickets': recent_tickets,

        # SLA information
        'response_breached_tickets': response_breached_tickets,
        'resolution_breached_tickets': resolution_breached_tickets,
        'escalated_tickets' : escalated_tickets,
        'escalated_count' :escalated_count,
    })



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

