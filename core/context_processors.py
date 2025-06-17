from django.conf import settings
from core.models import Job

def firebase_config(request):
    """Add Firebase configuration to the context of all templates."""
    return {
        'firebase_api_key': getattr(settings, 'FIREBASE_API_KEY', 'AIzaSyDqssArXoJr5tt18fLVa27HVvJfzUekvTU'),
        'firebase_project_id': getattr(settings, 'FIREBASE_PROJECT_ID', 'deliverease-4c8c4'),
        'VAPID_KEY': getattr(settings, 'VAPID_KEY', ''),
    }

def job_counts(request):
    """Add job counts to template context for authenticated users."""
    context = {}
    if request.user.is_authenticated:
        # Add job counts here
        context['total_jobs'] = Job.objects.filter().count()
        # Add more counts as needed
    return context

def customer_data(request):
    """Add customer data to template context for authenticated customers."""
    context = {}
    if request.user.is_authenticated and hasattr(request.user, 'customer'):
        customer = request.user.customer
        customer_total_jobs = Job.objects.filter(customer=customer).count()
        active_jobs = Job.objects.filter(customer=customer, status__in=[
            Job.PROCESSING_STATUS,
            Job.PICKING_STATUS,
            Job.DELIVERING_STATUS
        ]).count()
        archived_jobs = Job.objects.filter(customer=customer, status__in=[
            Job.COMPLETED_STATUS,
            # Job.CANCELED_STATUS
        ]).count()

        context.update({
            'customer_total_jobs': customer_total_jobs,
            'customer_active_jobs': active_jobs,
            'customer_archived_jobs': archived_jobs,
        })
    return context

def user_roles(request):
    """Add user role flags to the context."""
    context = {
        'is_customer': False,
        'is_courier': False,
    }

    if request.user.is_authenticated:
        # Check if user is a customer
        try:
            if hasattr(request.user, 'customer'):
                context['is_customer'] = True
        except:
            pass

        # Check if user is a courier
        try:
            if hasattr(request.user, 'courier'):
                context['is_courier'] = True
                context['courier_verified'] = (request.user.courier.verification_status == 'approved')
        except:
            pass

    return context
