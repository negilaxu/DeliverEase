import requests
import stripe
import firebase_admin
import urllib.parse
import logging
from firebase_admin import credentials, auth
from firebase_admin import messaging

from django.utils import timezone
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import get_object_or_404

from django.http import HttpResponse
from django.utils import timezone
from .forms import CourierApplicationForm
from core.customer import forms
from core.models import *
from core.firebase_config import initialize_firebase

try:
    app = firebase_admin.get_app()
except ValueError:
    app = initialize_firebase()

# try:
#     app = firebase_admin.get_app()
# except ValueError:
#     cred = credentials.Certificate(settings.FIREBASE_ADMIN_CREDENTIAL)
#     firebase_admin.initialize_app(cred)

stripe.api_key = settings.STRIPE_API_SECRET_KEY

# Create your views here.
@login_required()
def home(request):
    return redirect(reverse('customer:profile'))

@login_required(login_url="/sign-in/")
def become_courier(request):
    # Check if user already has a complete courier profile
    try:
        courier = request.user.courier

        # If courier profile exists and is complete, redirect to appropriate page
        if courier.is_profile_complete():
            if courier.verification_status == Courier.VERIFICATION_PENDING:
                return redirect(reverse('courier:verification_status'))
            elif courier.verification_status == Courier.VERIFICATION_APPROVED:
                return redirect(reverse('courier:home'))
            else:
                return redirect(reverse('courier:verification'))

        # If courier profile exists but is incomplete, let them continue with the form
        # We'll pre-fill the form with existing data
    except Courier.DoesNotExist:
        courier = None

    if request.method == "POST":
        form = CourierApplicationForm(request.POST, request.FILES, instance=courier)

        if form.is_valid():
            # Save but don't commit yet
            new_courier = form.save(commit=False)

            if not courier:  # If creating a new courier profile
                new_courier.user = request.user

            # Set verification status
            if 'id_image' in request.FILES:
                new_courier.verification_status = Courier.VERIFICATION_PENDING
            else:
                new_courier.verification_status = Courier.VERIFICATION_NOT_SUBMITTED

            new_courier.save()

            messages.success(request, "Your courier application has been submitted!")

            # Redirect based on verification status
            if new_courier.verification_status == Courier.VERIFICATION_PENDING:
                return redirect(reverse('courier:verification_status'))
            else:
                return redirect(reverse('courier:verification'))
    else:
        # Pre-fill form with existing data if courier profile exists
        form = CourierApplicationForm(instance=courier)

    return render(request, 'customer/become_courier.html', {'form': form})

@login_required(login_url='/sign-in/?next=/customer/')
def profile_page(request):
    user_form = forms.BasicUserForm(instance=request.user)
    customer_form = forms.BasicCustomerForm(instance=request.user.customer)
    password_form = PasswordChangeForm(request.user)

    if request.method == "POST":

        if request.POST.get('action') == 'update_profile':
            user_form = forms.BasicUserForm(request.POST, instance=request.user)
            customer_form = forms.BasicCustomerForm(request.POST, request.FILES, instance=request.user.customer)

            if user_form.is_valid() and customer_form.is_valid():
                user_form.save()
                customer_form.save()

                messages.success(request, 'Your profile has been updated')
                return redirect(reverse('customer:profile'))

        elif request.POST.get('action') == 'update_password':
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)

                messages.success(request, 'Your password has been updated')
                return redirect(reverse('customer:profile'))

        elif request.POST.get('action') == 'update_phone':
            try:
                # Get the token from POST data
                id_token = request.POST.get('id_token')
                if not id_token:
                    messages.error(request, 'No verification token provided')
                    return redirect(reverse('customer:profile'))

                # Verify the Firebase token
                decoded_token = auth.verify_id_token(id_token)
                phone_number = decoded_token.get('phone_number')

                if not phone_number:
                    messages.error(request, 'No phone number found in verification token')
                    return redirect(reverse('customer:profile'))

                # Update user's phone number
                request.user.customer.phone_number = phone_number
                request.user.customer.save()

                messages.success(request, 'Phone number verified and updated successfully')
                return redirect(reverse('customer:profile'))

            except Exception as e:
                print(f"Phone verification error: {str(e)}")  # For debugging
                messages.error(request, 'Failed to verify phone number')
                return redirect(reverse('customer:profile'))

    return render(request, 'customer/profile.html', {
        "user_form": user_form,
        "customer_form": customer_form,
        "password_form": password_form,
        "firebase_api_key": settings.FIREBASE_API_KEY,
    })

@login_required(login_url="/sign-in/?next=/customer/")
def courier_profile(request, courier_id):
    """View a courier's profile"""
    try:
        courier = get_object_or_404(Courier, id=courier_id)

        # Get jobs this courier has completed for the current customer
        customer_jobs = Job.objects.filter(
            customer=request.user.customer,
            courier=courier
        ).order_by('-created_at')

        # Get completed deliveries count
        completed_deliveries = Job.objects.filter(
            courier=courier,
            status=Job.COMPLETED_STATUS
        ).count()

        reviews = CourierReview.objects.filter(
            courier=courier
        ).order_by('-created_at')[:5]  # Get 5 most recent reviews

        context = {
            'courier': courier,
            'customer_jobs': customer_jobs,
            'completed_deliveries': completed_deliveries,
            'reviews': reviews
        }
    except ValueError:
        messages.error(request, "Courier not found")
        return redirect(reverse('customer:current_jobs'))

    return render(request, 'customer/courier_profile.html', context)

@login_required(login_url="/sign-in/?next=/customer/")
def payment_method_page(request):
    current_customer = request.user.customer

    # Handle card removal
    if request.method == "POST":
        if current_customer.stripe_payment_method_id:
            stripe.PaymentMethod.detach(current_customer.stripe_payment_method_id)
        current_customer.stripe_payment_method_id = ""
        current_customer.stripe_card_last4 = ""
        current_customer.save()
        return redirect('customer:payment_method')

    # Create Stripe customer if needed (only makes API call when necessary)
    if not current_customer.stripe_customer_id:
        current_customer.stripe_customer_id = stripe.Customer.create()['id']
        current_customer.save()

    # Check if we already have a payment method saved
    if current_customer.stripe_payment_method_id:
        return render(request, 'customer/payment_method.html', {
            'STRIPE_API_PUBLIC_KEY': settings.STRIPE_API_PUBLIC_KEY,
        })

    # Only make these API calls if we don't have a saved payment method
    payment_methods = stripe.PaymentMethod.list(
        customer=current_customer.stripe_customer_id,
        type="card",
        limit=1  # Only get the first card
    )

    if payment_methods.data:
        current_customer.stripe_payment_method_id = payment_methods.data[0].id
        current_customer.stripe_card_last4 = payment_methods.data[0].card.last4
        current_customer.save()
        return render(request, 'customer/payment_method.html')

    # Only create SetupIntent if we get here (no existing card)
    intent = stripe.SetupIntent.create(
        customer=current_customer.stripe_customer_id,
        automatic_payment_methods={'enabled': True},
    )

    return render(request, 'customer/payment_method.html', {
        'client_secret': intent.client_secret,
        'STRIPE_API_PUBLIC_KEY': settings.STRIPE_API_PUBLIC_KEY,
    })

@login_required(login_url="/sign-in/?next=/customer/")
def create_job_page(request):
    current_customer = request.user.customer

    USE_COORDINATES_ONLY = True  # Set to False when ready for production

    # Check for payment method
    if not current_customer.stripe_payment_method_id:
        return redirect(reverse('customer:payment_method'))

    # Check for existing active jobs
    has_current_job = Job.objects.filter(
        customer=current_customer,
        status__in=[
            Job.PROCESSING_STATUS,
            Job.PICKING_STATUS,
            Job.DELIVERING_STATUS,
        ]
    ).exists()

    if has_current_job:
        messages.warning(request, "You currently have a processing job.")
        return redirect(reverse('customer:current_jobs'))

    # Get or create a job with CREATING_STATUS
    creating_job = Job.objects.filter(customer=current_customer, status=Job.CREATING_STATUS).last()
    if not creating_job:
        creating_job = Job.objects.create(customer=current_customer, status=Job.CREATING_STATUS)

    # Initialize forms
    step1_form = forms.JobCreateSetup1Form(instance=creating_job)
    step2_form = forms.JobCreateSetup2Form(instance=creating_job)
    step3_form = forms.JobCreateSetup3Form(instance=creating_job)

    # if request.method == "POST":
    #     # Check if this is a clear job request
    #     if 'clear_job' in request.POST:
    #         # Delete the current job if it exists
    #         if creating_job:
    #             creating_job.delete()

    #             messages.success(request, 'Job cleared successfully.')
    #             return redirect(reverse('customer:create_job'))

    if request.method == 'POST':
        # Check if this is a clear job request
        if 'clear_job' in request.POST:
            # Delete the current job if it exists
            if creating_job:
                creating_job.delete()

                messages.success(request, 'Job cleared successfully.')
                return redirect(reverse('customer:create_job'))
        if request.POST.get('step') == '1':
            step1_form = forms.JobCreateSetup1Form(request.POST, request.FILES, instance=creating_job)
            if step1_form.is_valid():
                creating_job = step1_form.save(commit=False)
                creating_job.customer = current_customer
                creating_job.save()
                messages.success(request, 'Job details saved successfully.')
                return redirect(reverse('customer:create_job'))
            else:
                messages.error(request, 'Please correct the errors below.')

        elif request.POST.get('step') == '2':
            step2_form = forms.JobCreateSetup2Form(request.POST, instance=creating_job)
            if step2_form.is_valid():
                creating_job = step2_form.save(commit=False)
                creating_job.pickup_lat = request.POST.get('pickup_lat')
                creating_job.pickup_lng = request.POST.get('pickup_lng')
                creating_job.save()
                messages.success(request, 'Pickup details saved successfully.')
                return redirect(reverse('customer:create_job'))
            else:
                messages.error(request, 'Please correct the errors below.')

        elif request.POST.get('step') == '3':
            step3_form = forms.JobCreateSetup3Form(request.POST, instance=creating_job)
            if step3_form.is_valid():
                creating_job = step3_form.save(commit=False)
                creating_job.delivery_lat = request.POST.get('delivery_lat')
                creating_job.delivery_lng = request.POST.get('delivery_lng')

                # Validate coordinates
                try:
                    if not USE_COORDINATES_ONLY and creating_job.pickup_address and creating_job.delivery_address:
                        # If addresses are provided, use them for distance calculation
                        pass
                    if creating_job.delivery_lat:
                        creating_job.delivery_lat = float(creating_job.delivery_lat)
                    if creating_job.delivery_lng:
                        creating_job.delivery_lng = float(creating_job.delivery_lng)
                except ValueError:
                    messages.error(request, 'Invalid coordinates provided.')
                    return render(request, 'customer/create_job.html', context)

                # Calculate distance and price
                try:
                    # Set default values first (in case calculation fails)
                    creating_job.distance = 0
                    creating_job.duration = 0
                    creating_job.price = 10  # Minimum price

                    # First try with addresses if available
                    if creating_job.pickup_address and creating_job.delivery_address:
                        pickup_encoded = urllib.parse.quote(creating_job.pickup_address)
                        delivery_encoded = urllib.parse.quote(creating_job.delivery_address)

                        api_url = "https://maps.googleapis.com/maps/api/distancematrix/json?origins={}&destinations={}&mode=driving&key={}".format(
                            pickup_encoded, delivery_encoded, settings.GOOGLE_MAP_API_KEY
                        )

                        print(f"Making API request to: {api_url}")
                        r = requests.get(api_url)
                        r.raise_for_status()
                        result = r.json()
                        print(f"API response: {result}")

                        if (result['status'] == 'OK' and
                            result.get('rows') and
                            result['rows'][0].get('elements') and
                            result['rows'][0]['elements'][0].get('status') == 'OK' and
                            'distance' in result['rows'][0]['elements'][0]):

                            distance = result['rows'][0]['elements'][0]['distance']['value']
                            duration = result['rows'][0]['elements'][0]['duration']['value']
                            creating_job.distance = round(distance / 1000, 2)  # Convert to km
                            creating_job.duration = round(duration / 60)  # Convert to minutes
                        else:
                            print(f"API returned invalid response: {result}")
                            # Try fallback method with coordinates
                            raise ValueError(f"Invalid response from Google Maps API: {result['status']}")

                    # Fallback to coordinate calculation if addresses failed or aren't available
                    if creating_job.distance == 0 and creating_job.pickup_lat and creating_job.pickup_lng and creating_job.delivery_lat and creating_job.delivery_lng:
                        print("Using coordinate-based distance calculation")

                        # Use Haversine formula to calculate distance
                        from math import radians, cos, sin, asin, sqrt

                        def haversine(lat1, lon1, lat2, lon2):
                            """Calculate the great circle distance between two points on the earth"""
                            try:
                                # Convert decimal degrees to radians
                                lat1, lon1, lat2, lon2 = map(float, [lat1, lon1, lat2, lon2])
                                lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

                                # Haversine formula
                                dlon = lon2 - lon1
                                dlat = lat2 - lat1
                                a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
                                c = 2 * asin(sqrt(a))
                                r = 6371  # Radius of earth in kilometers
                                return c * r
                            except Exception as e:
                                print(f"Haversine calculation error: {e}")
                                return 0

                        distance_km = haversine(
                            creating_job.pickup_lat, creating_job.pickup_lng,
                            creating_job.delivery_lat, creating_job.delivery_lng
                        )

                        # Use a simpler approach for duration - assume average speed of 30 km/h
                        duration_minutes = (distance_km / 30) * 60

                        creating_job.distance = round(distance_km, 2)
                        creating_job.duration = round(duration_minutes)
                        print(f"Calculated distance: {creating_job.distance}km, duration: {creating_job.duration}mins")

                    # Use the sophisticated pricing model you already have
                    if creating_job.distance > 0:
                        creating_job.price = calculate_delivery_price(creating_job.distance)
                        print(f"Calculated price: ${creating_job.price}")
                    else:
                        creating_job.price = 10  # Minimum price
                        print("Using minimum price of $10")

                except Exception as e:
                    import traceback
                    print(f"Error calculating distance: {e}")
                    print(traceback.format_exc())
                    messages.error(request, 'Could not calculate distance. Please check the addresses and try again.')

                    # Ensure we have fallback values
                    if not creating_job.distance:
                        creating_job.distance = 0
                    if not creating_job.duration:
                        creating_job.duration = 0
                    if not creating_job.price:
                        creating_job.price = 10  # Minimum price

                creating_job.save()

        elif request.POST.get('step') == '4':
            # Step 4 - finalize job creation
            if not creating_job.pickup_name or not creating_job.delivery_name:
                messages.error(request, "Please complete all job details before finalizing.")
                return redirect(reverse('customer:create_job'))
            creating_job.status = Job.PROCESSING_STATUS
            creating_job.save()

            try:
                # Get all couriers with valid FCM tokens
                couriers = Courier.objects.all().exclude(fcm_token__isnull=True).exclude(fcm_token='')
                registration_tokens = [courier.fcm_token for courier in couriers]

                if registration_tokens:
                    # Get job image URL or use default
                    image_url = creating_job.photo.url if creating_job.photo else '/static/images/default-package.png'

                    # Create notification message
                    message = messaging.MulticastMessage(
                        notification=messaging.Notification(
                            title=f"New Job: {creating_job.name}",
                            body=f"${creating_job.price} - {creating_job.pickup_address} to {creating_job.delivery_address}",
                        ),
                        webpush=messaging.WebpushConfig(
                            notification=messaging.WebpushNotification(
                                icon=image_url,
                            ),
                            fcm_options=messaging.WebpushFCMOptions(
                                link=settings.NOTIFICATION_URL + reverse('courier:available_jobs'),
                            ),
                        ),
                        data={
                            'job_id': str(creating_job.id),
                            'price': str(creating_job.price),
                            'pickup': creating_job.pickup_address,
                            'delivery': creating_job.delivery_address,
                        },
                        tokens=registration_tokens
                    )

                    # Send the notification
                    response = messaging.send_multicast(message)
                    print(f'Notification sent: {response.success_count} successful, {response.failure_count} failed')

                    # Log any failures for debugging
                    if response.failure_count > 0:
                        for idx, resp in enumerate(response.responses):
                            if not resp.success:
                                print(f'Failed to send to token {idx}: {resp.exception}')
            except Exception as e:
                print(f"Notification failed: {str(e)}")
                # Don't let notification failures stop the job creation process

            messages.success(request, 'Job created successfully! Couriers have been notified.')
            return redirect(reverse('customer:current_jobs'))

    # Determine the current step
    if creating_job.delivery_name:
        current_step = 4
    elif creating_job.pickup_name:
        current_step = 3
    elif creating_job.name:
        current_step = 2
    else:
        current_step = 1

    return render(request, 'customer/create_job.html', {
        "job": creating_job,
        "step": current_step,
        "step1_form": step1_form,
        "step2_form": step2_form,
        "step3_form": step3_form,
        "GOOGLE_MAP_API_KEY": settings.GOOGLE_MAP_API_KEY,
    })

@login_required(login_url="/sign-in/?next=/customer/")
def current_jobs_page(request):
    jobs = Job.objects.filter(
        customer = request.user.customer,
        status__in=[
            Job.PROCESSING_STATUS,
            Job.PICKING_STATUS,
            Job.DELIVERING_STATUS,
            Job.DELIVERED_STATUS,
        ]
    )

    return render(request, 'customer/jobs.html', {
        "jobs": jobs,
    })

@login_required(login_url="/sign-in/?next=/customer/")
def archived_jobs_page(request):
    jobs = Job.objects.filter(
        customer = request.user.customer,
        status__in=[
            Job.COMPLETED_STATUS,
            Job.CANCELLED_STATUS,
        ]
    )

    return render(request, 'customer/jobs.html', {
        "jobs": jobs,
    })

@login_required(login_url="/sign-in/?next=/customer/")
def job_page(request, job_id):
    job = Job.objects.get(id=job_id)

    if request.method == 'POST' and job.status == Job.PROCESSING_STATUS:
        job.status = Job.CANCELLED_STATUS
        job.save()
        messages.success(request, 'Job cancelled successfully')
        return redirect(reverse('customer:archived_jobs'))

    return render(request, 'customer/job.html', {
        "job": job,
        "firebase_api_key": settings.FIREBASE_API_KEY,
        "GOOGLE_MAP_API_KEY": settings.GOOGLE_MAP_API_KEY
    })

@login_required(login_url="/sign-in/?next=/customer/")
def job_tracking_page(request, job_id):
    try:
        job = Job.objects.get(id=job_id, customer__user=request.user)

        # Allow tracking for active jobs with assigned couriers
        if job.status not in [Job.PICKING_STATUS, Job.DELIVERING_STATUS, Job.DELIVERED_STATUS] or not job.courier:
            messages.warning(request, 'This job cannot be tracked at this time')
            return redirect(reverse('customer:job', args=[job_id]))

        if not job.courier:
            messages.warning(request, "No courier assigned to this job yet")
            return redirect(reverse('customer:job', args=[job_id]))

        return render(request, 'customer/job_tracking.html', {
            'job': job,
            'GOOGLE_MAP_API_KEY': settings.GOOGLE_MAP_API_KEY
        })

    except Job.DoesNotExist:
        messages.error(request, "Job not found")
        return redirect(reverse('customer:current_jobs'))

# More sophisticated pricing model
def calculate_delivery_price(distance_km):
    """
    Calculate delivery price based on distance with a tiered pricing model
    """
    if distance_km <= 0:
        return 10.00  # Minimum price

    # Base fee
    base_fee = 5.00

    # Tiered distance pricing
    if distance_km <= 3:
        # $3.00 per km for first 3 km
        distance_fee = distance_km * 3.00
    elif distance_km <= 10:
        # $3.00 per km for first 3 km + $2.50 for each additional km up to 10
        distance_fee = (3 * 3.00) + ((distance_km - 3) * 2.50)
    else:
        # $3.00 per km for first 3 km + $2.50 for next 7 km + $2.00 for each additional km
        distance_fee = (3 * 3.00) + (7 * 2.50) + ((distance_km - 10) * 2.00)

    total = base_fee + distance_fee
    return max(10.00, round(total, 2))  # Minimum $10.00, rounded to 2 decimal places

@login_required(login_url="/sign-in/?next=/customer/")
def confirm_delivery(request, job_id):
    job = get_object_or_404(Job, id=job_id, customer=request.user.customer)

    if request.method == "POST" and job.status == Job.DELIVERED_STATUS:
        job.status = Job.COMPLETED_STATUS
        job.completed_at = timezone.now()
        job.save()

        messages.success(request, "Delivery confirmed. Thank you!")
        return redirect(reverse('customer:job', args=[job_id]))

    return redirect(reverse('customer:job', args=[job_id]))

@login_required(login_url="/sign-in/?next=/customer/")
def report_not_received(request, job_id):
    job = get_object_or_404(Job, id=job_id, customer=request.user.customer)

    if request.method == "POST" and job.status == Job.DELIVERED_STATUS:
        # Instead of creating a disputed status, we could revert to DELIVERING_STATUS
        job.status = Job.DELIVERING_STATUS
        job.save()

        # Notify courier
        try:
            if job.courier and hasattr(job.courier, 'fcm_token') and job.courier.fcm_token:
                message = messaging.Message(
                    notification=messaging.Notification(
                        title="Delivery Issue Reported",
                        body=f"Customer reported they did not receive package for job #{job.id}."
                    ),
                    token=job.courier.fcm_token
                )
                messaging.send(message)
        except Exception as e:
            print(f"Failed to send notification to courier: {e}")

        messages.warning(request, "You've reported this package as not received. The courier has been notified.")
        return redirect(reverse('customer:job', args=[job_id]))

    return redirect(reverse('customer:job', args=[job_id]))

@login_required(login_url="/sign-in/?next=/customer/")
def submit_courier_review(request, job_id):
    """Submit a review for a courier after job completion"""
    job = get_object_or_404(Job, id=job_id, customer=request.user.customer)

    # Only allow reviews for completed jobs with a courier
    if job.status != Job.COMPLETED_STATUS or not job.courier:
        messages.error(request, "You can only review completed deliveries.")
        return redirect(reverse('customer:job', args=[job_id]))

    if request.method == 'POST':
        form = forms.CourierReviewForm(request.POST)
        if form.is_valid():
            # Check if review already exists
            review, created = CourierReview.objects.get_or_create(
                customer=request.user.customer,
                job=job,
                courier=job.courier,
                defaults={
                    'rating': form.cleaned_data['rating'],
                    'comment': form.cleaned_data['comment']
                }
            )

            # If review exists, update it
            if not created:
                review.rating = form.cleaned_data['rating']
                review.comment = form.cleaned_data['comment']
                review.save()

            messages.success(request, "Thank you for your review!")
            return redirect(reverse('customer:job', args=[job_id]))
    else:
        # Check if review already exists
        try:
            existing_review = CourierReview.objects.get(
                customer=request.user.customer,
                job=job
            )
            form = forms.CourierReviewForm(instance=existing_review)
        except CourierReview.DoesNotExist:
            form = forms.CourierReviewForm()

    return render(request, 'customer/courier_review.html', {
        'form': form,
        'job': job
    })
