import json
import logging
import firebase_admin
from firebase_admin import messaging, db
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from django.utils import timezone
from core.models import Job, CourierLocation

from core.models import *
from core.firebase_config import initialize_firebase

logger = logging.getLogger(__name__)

try:
    app = firebase_admin.get_app()
except ValueError:
    app = initialize_firebase()

@csrf_exempt
@login_required(login_url="/courier/sign_in/")
def available_jobs_api(request):
    jobs = list(Job.objects.filter(status=Job.PROCESSING_STATUS).values(
        'id', 'name', 'pickup_lat', 'pickup_lng', 'delivery_lat', 'delivery_lng', 'price', 'distance', 'pickup_address', 'delivery_address'
    ))

    return JsonResponse({
        "success": True,
        "jobs": jobs,
    })

@csrf_exempt
@login_required(login_url="/courier/sign_in/")
def current_job_update_api(request, job_id):
    """API endpoint to update a courier job with photos."""
    try:
        # Get the job with validation
        job = get_object_or_404(Job, id=job_id, courier=request.user.courier)

        # Check which photo type is being uploaded
        if 'pickup_photo' in request.FILES:
            photo = request.FILES['pickup_photo']

            # Use Django's built-in file storage system to save the file
            job.pickup_photo = photo
            job.picked_at = timezone.now()
            job.status = Job.DELIVERING_STATUS
            job.save()

            # Send real-time notification to customer
            try:
                from firebase_admin import messaging, db

                # Reference to job updates in Firebase
                ref = db.reference(f'job_updates/{job.id}')
                ref.update({
                    'pickup_photo_url': job.pickup_photo.url,
                    'picked_at': job.picked_at.isoformat(),
                    'status': job.status,
                    'updated_at': timezone.now().isoformat()
                })

                # Send notification to customer if they have FCM token
                if job.customer.fcm_token:
                    message = messaging.Message(
                        notification=messaging.Notification(
                            title="Package Picked Up",
                            body="Your package has been picked up and is on its way!"
                        ),
                        data={
                            'job_id': str(job.id),
                            'photo_type': 'pickup',
                            'photo_url': job.pickup_photo.url,
                            'status': job.status
                        },
                        token=job.customer.fcm_token
                    )
                    messaging.send(message)
            except Exception:
                # Log but don't fail if notification fails
                logger.warning("Failed to send pickup notification.", exc_info=True)

            return JsonResponse({'success': True})

        elif 'delivery_photo' in request.FILES:
            photo = request.FILES['delivery_photo']

            job.delivery_photo = photo
            job.delivered_at = timezone.now()
            job.status = Job.DELIVERED_STATUS
            job.save()

            try:
                from firebase_admin import messaging, db

                # Reference to job updates in Firebase
                ref = db.reference(f'job_updates/{job.id}')
                ref.update({
                    'delivery_photo_url': job.delivery_photo.url,
                    'delivered_at': job.delivered_at.isoformat(),
                    'status': job.status,
                    'updated_at': timezone.now().isoformat()
                })

                # Send notification to customer if they have FCM token
                if job.customer.fcm_token:
                    message = messaging.Message(
                        notification=messaging.Notification(
                            title="Package Delivered!",
                            body="Your package has been successfully delivered!"
                        ),
                        data={
                            'job_id': str(job.id),
                            'photo_type': 'delivery',
                            'photo_url': job.delivery_photo.url,
                            'status': job.status
                        },
                        token=job.customer.fcm_token
                    )
                    messaging.send(message)
            except Exception:
                # Log but don't fail if notification fails
                logger.warning("Failed to send delivery notification.", exc_info=True)

            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'error': 'No photo found in request'}, status=400)

    except Exception as e:
        logger.exception("Failed to process job photo upload.")
        # Return error response
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@login_required(login_url="/courier/sign_in/")
def fcm_token_update_api(request):
    """Update FCM token for a courier."""
    try:
        courier = request.user.courier
        fcm_token = request.GET.get('fcm_token')

        if fcm_token:
            # Update the token
            courier.fcm_token = fcm_token
            courier.save()
            return JsonResponse({
                'success': True,
                'message': 'FCM token updated successfully'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'No FCM token provided'
            }, status=400)

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

@require_GET
@login_required(login_url="/sign-in/")
def get_courier_location(request, job_id):
    try:
        job = get_object_or_404(Job, id=job_id)

        # Security check - only allow customer who owns job or courier assigned to job
        is_authorized = (
            hasattr(request.user, 'customer') and request.user.customer == job.customer or
            hasattr(request.user, 'courier') and request.user.courier == job.courier
        )

        if not is_authorized:
            return JsonResponse({
                'status': 'error',
                'message': 'Unauthorized access to job location'
            }, status=403)

        # If job has assigned courier, get location
        if job.courier:
            location = CourierLocation.objects.filter(courier=job.courier).order_by('-last_updated').first()

            if location:
                # Check if location is recent (within last 5 minutes)
                time_threshold = timezone.now() - timezone.timedelta(minutes=5)
                is_recent = location.last_updated >= time_threshold

                return JsonResponse({
                    'status': 'success',
                    'latitude': float(location.latitude),
                    'longitude': float(location.longitude),
                    'last_updated': location.last_updated.isoformat(),
                    'is_recent': is_recent
                })
            else:
                return JsonResponse({
                    'status': 'not_found',
                    'message': 'No location data available',
                    'latitude': None,
                    'longitude': None
                })
        else:
            return JsonResponse({
                'status': 'not_assigned',
                'message': 'No courier assigned to this job',
                'latitude': None,
                'longitude': None
            })

    except Job.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Job not found'
        }, status=404)
    except Exception as e:
        logger.exception("Failed to retrieve courier location.")
        return JsonResponse({
            'status': 'error',
            'message': str(e),
            'latitude': None,
            'longitude': None
        }, status=500)

@csrf_exempt
def update_courier_location(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            courier_id = data.get('courier_id')
            latitude = data.get('latitude')
            longitude = data.get('longitude')
            accuracy = data.get('accuracy', 0)

            courier = Courier.objects.get(id=courier_id)

            # Update or create courier location
            location, created = CourierLocation.objects.update_or_create(
                courier=courier,
                defaults={
                    'latitude': latitude,
                    'longitude': longitude,
                    'accuracy': accuracy
                }
            )

            # Also update courier model for backward compatibility
            courier.latitude = latitude
            courier.longitude = longitude
            courier.save()

            return JsonResponse({'status': 'success'})
        except Courier.DoesNotExist:
            return JsonResponse({'error': 'Courier not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Invalid request method'}, status=405)
