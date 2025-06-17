import json
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.conf import settings
from django.contrib import messages
from .decorators import courier_verification_required

from django.http import JsonResponse
from django.utils import timezone
from django.shortcuts import get_object_or_404
from core.models import *
from core.courier import forms
from core.utils.paypal import PayPalClient

# Create your views here.
@login_required(login_url="/sign-in/?next=/courier/")
def home(request):
    # First, check if the user has a courier profile at all
    try:
        courier = request.user.courier

        # Check if courier profile is complete enough for verification
        if not courier.is_profile_complete():
            messages.warning(request, "Please complete your courier profile first.")
            return redirect(reverse('customer:become_courier'))

        # Check verification status
        if courier.verification_status != courier.VERIFICATION_APPROVED:
            if courier.verification_status == courier.VERIFICATION_PENDING:
                return redirect(reverse('courier:verification_status'))
            else:
                return redirect(reverse('courier:verification'))
    except Courier.DoesNotExist:
        # Redirect to become_courier page if no courier profile exists
        messages.info(request, "You need to set up your courier profile first.")
        return redirect(reverse('customer:become_courier'))

    return redirect(reverse('courier:available_jobs'))

@login_required(login_url="/sign-in/?next=/courier/")
def edit_profile(request):
    """Edit courier profile information"""
    try:
        courier = request.user.courier
    except Courier.DoesNotExist:
        messages.error(request, "You do not have a courier profile.")
        return redirect(reverse('courier:home'))

    form = forms.CourierProfileForm(instance=courier)

    if request.method == 'POST':
        form = forms.CourierProfileForm(request.POST, instance=courier)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated successfully.")
            return redirect('courier:profile')

    return render(request, 'courier/edit_profile.html', {
        'form': form
    })

@login_required(login_url="/sign-in/?next=/courier/")
def update_profile_photo(request):
    if request.method == 'POST':
        try:
            courier = request.user.courier

            # Check if the user wants to remove the photo
            if request.POST.get('remove_photo'):
                if courier.profile_photo:
                    courier.profile_photo.delete()
                courier.profile_photo = None
                courier.save()
                messages.success(request, "Profile photo removed successfully")
                return redirect('courier:profile')

            # Handle new photo upload
            if 'profile_photo' in request.FILES:
                # Delete old photo if it exists
                if courier.profile_photo:
                    courier.profile_photo.delete()

                courier.profile_photo = request.FILES['profile_photo']
                courier.save()
                messages.success(request, "Profile photo updated successfully")
            else:
                messages.error(request, "No photo was selected")

        except Exception as e:
            messages.error(request, f"Error updating profile photo: {str(e)}")

    return redirect('courier:profile')

@login_required(login_url="/sign-in/?next=/courier/")
def verification_page(request):
    try:
        courier = request.user.courier

        # Check if profile is complete enough for verification
        if not courier.is_profile_complete():
            messages.warning(request, "Please complete your courier profile first.")
            return redirect(reverse('customer:become_courier'))

    except Courier.DoesNotExist:
        # If user doesn't have a courier profile but has a customer profile,
        # redirect to the become_courier page
        if hasattr(request.user, 'customer'):
            messages.info(request, "Please complete your courier application first.")
            return redirect(reverse('customer:become_courier'))

        messages.error(request, "You do not have a courier profile.")
        return redirect(reverse('sign_in'))

    # If already approved, redirect to home
    if courier.verification_status == Courier.VERIFICATION_APPROVED:
        return redirect(reverse('courier:home'))

    form = forms.CourierVerificationForm(instance=courier)

    if request.method == 'POST':
        form = forms.CourierVerificationForm(
            request.POST,
            request.FILES,
            instance=courier
        )

        if form.is_valid():
            courier = form.save(commit=False)
            courier.verification_status = Courier.VERIFICATION_PENDING
            courier.save()

            messages.success(request, "Your verification document has been submitted. Please wait for approval.")
            return redirect(reverse('courier:verification_status'))

    return render(request, 'courier/verification.html', {
        'form': form,
    })

@login_required(login_url="/sign-in/?next=/courier/")
def verification_status_page(request):
    try:
        courier = request.user.courier
    except Courier.DoesNotExist:
        messages.error(request, "You do not have a courier profile.")
        return redirect(reverse('courier:home'))

    # If approved, redirect to home
    if courier.verification_status == Courier.VERIFICATION_APPROVED:
        return redirect(reverse('courier:home'))

    return render(request, 'courier/verification_status.html', {
        'courier': courier,
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def available_jobs_page(request):
    return render(request, 'courier/available_jobs.html', {
        "GOOGLE_MAP_API_KEY": settings.GOOGLE_MAP_API_KEY,
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def available_job_page(request, id):
    job = Job.objects.filter(id=id, status=Job.PROCESSING_STATUS).last()

    if not job:
        return redirect(reverse('courier:available_jobs'))

    if request.method == 'POST':
        job.courier = request.user.courier
        job.status = Job.PICKING_STATUS
        job.save()

        return redirect(reverse('courier:available_jobs'))

    return render(request, 'courier/available_job.html', {
        "job": job,
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def current_job_page(request):
    job = Job.objects.filter(
        courier=request.user.courier,
        status__in = [
            Job.PICKING_STATUS,
            Job.DELIVERING_STATUS,
            Job.DELIVERED_STATUS
        ]
        ).last()

    if job and job.status == Job.DELIVERED_STATUS:
        # If job is delivered, show the awaiting confirmation page instead
        return render(request, 'courier/awaiting_confirmation.html', {
            "job": job,
        })

    return render(request, 'courier/current_job.html', {
        "job": job,
        "GOOGLE_MAP_API_KEY": settings.GOOGLE_MAP_API_KEY,
        "firebase_api_key": settings.FIREBASE_API_KEY,
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def current_job_take_photo_page(request, id):
    job = Job.objects.filter(
        id=id,
        courier=request.user.courier,
        status__in=[
            Job.PICKING_STATUS,
            Job.DELIVERING_STATUS
        ]
    ).last()

    if not job:
        return redirect(reverse('courier:current_job'))

    if request.method == 'POST':
        # Update job status after photo upload
        if job.status == Job.PICKING_STATUS:
            job.status = Job.DELIVERING_STATUS
        elif job.status == Job.DELIVERING_STATUS:
            job.status = Job.DELIVERED_STATUS
            job.delivered_at = timezone.now()

        job.save()
        return redirect(reverse('courier:current_job'))

    redirect_url = reverse('courier:current_job')

    return render(request, 'courier/current_job_take_photo.html', {
        "job": job,
        "redirect_url": redirect_url
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def job_complete_page(request):
    # Get latest completed job
    job = Job.objects.filter(
        courier=request.user.courier,
        status=Job.COMPLETED_STATUS  # Only truly completed jobs
    ).order_by('-completed_at').first()

    # If no completed job or if still in delivered status, redirect
    if not job:
        messages.info(request, "No completed jobs found.")
        return redirect(reverse('courier:available_jobs'))

    return render(request, 'courier/job_complete.html', {
        'job': job
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def archived_jobs_page(request):
    try:
        courier = request.user.courier
    except Courier.DoesNotExist:
        messages.error(request, "You do not have a courier profile.")
        return redirect(reverse('courier:home'))

    jobs = Job.objects.filter(
        courier=request.user.courier,
        status__in=[
            Job.COMPLETED_STATUS,
        ]
    )
    return render(request, 'courier/archived_jobs.html', {
        "jobs": jobs,
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def profile_page(request):
    try:
        courier = request.user.courier
    except Courier.DoesNotExist:
        messages.error(request, "You do not have a courier profile.")
        return redirect(reverse('courier:home'))

    jobs = Job.objects.filter(
        courier = request.user.courier,
        status = Job.COMPLETED_STATUS
    )

    courier_reviews = CourierReview.objects.filter(courier=request.user.courier).order_by('-created_at')
    total_earnings = round(sum(job.price for job in jobs) * 0.8, 2)
    total_jobs = len(jobs)
    total_km = sum(job.distance for job in jobs)

    return render(request, 'courier/profile.html', {
        'courier_reviews': courier_reviews,
        'total_earnings': total_earnings,
        'total_jobs': total_jobs,
        'total_km': total_km,
    })

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def payout_method_page(request):
    try:
        courier = request.user.courier
    except Courier.DoesNotExist:
        messages.error(request, "You do not have a courier profile.")
        return redirect(reverse('courier:home'))

    payout_form = forms.PayoutForm(instance=courier)

    if request.method == 'POST':
        payout_form = forms.PayoutForm(request.POST, instance=courier)
        if payout_form.is_valid():
            payout_form.save()

            # Process the payout
            paypal_client = PayPalClient()
            jobs = Job.objects.filter(courier=courier, status=Job.COMPLETED_STATUS)
            total_earnings = calculate_earnings(jobs)
            payout_response = paypal_client.create_payout(
                recipient_email=courier.paypal_email,
                amount=total_earnings  # Replace with the actual payout amount
            )

            if "error" in payout_response:
                messages.error(request, f"Failed to process payout: {payout_response['error']}")
            else:
                messages.success(request, "Payout processed successfully.")

            return redirect(reverse('courier:profile'))

    return render(request, 'courier/payout_method.html', {
        "payout_form": payout_form,
    })

def calculate_earnings(jobs):
    """Calculate courier earnings based on job prices"""
    return round(sum(job.price for job in jobs) * 0.8, 2)

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def archived_job_detail(request, job_id):
    """View details of an archived job"""
    job = get_object_or_404(Job, id=job_id, courier=request.user.courier, status=Job.COMPLETED_STATUS)

    return render(request, 'courier/archived_job_detail.html', {
        "job": job,
    })

@login_required(login_url='/sign-in/?next=/courier/')
def verification_details(request):
    return render(request, 'courier/verification_details.html')

@login_required(login_url="/sign-in/?next=/courier/")
def public_profile(request):
    # Get reviews for this courier
    courier_reviews = CourierReview.objects.filter(courier=request.user.courier).order_by('-created_at')

    return render(request, 'courier/public_profile.html', {
        'courier_reviews': courier_reviews
    })

@login_required(login_url='/sign-in/?next=/courier/')
def edit_bio(request):
    if request.method == 'POST':
        bio = request.POST.get('bio', '')
        request.user.courier.bio = bio
        request.user.courier.save()
        messages.success(request, 'Your bio has been updated.')
        return redirect('courier:profile')
    return render(request, 'courier/edit_bio.html')

@login_required(login_url='/sign-in/?next=/courier/')
def edit_languages(request):
    if request.method == 'POST':
        languages = request.POST.get('languages', '')
        request.user.courier.languages = languages
        request.user.courier.save()
        messages.success(request, 'Your languages have been updated.')
        return redirect('courier:profile')
    return render(request, 'courier/edit_languages.html')

@login_required(login_url='/sign-in/?next=/courier/')
def all_reviews(request):
    # Get reviews for this courier
    courier_reviews = CourierReview.objects.filter(courier=request.user.courier).order_by('-created_at')
    return render(request, 'courier/all_reviews.html', {
        'courier_reviews': courier_reviews
    })
