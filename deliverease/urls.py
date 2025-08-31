"""
URL configuration for deliverease project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
import os
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.http import HttpResponse
from django.conf import settings
from django.views.generic import RedirectView
from django.contrib.staticfiles.storage import staticfiles_storage
from django.conf.urls.static import static

from django.views.decorators.cache import cache_control
from django.views.generic import TemplateView


import logging
from core import views as core_views
from core.utils.pdf_utils import (
    customer_receipt_preview,
    customer_receipt_download,
    courier_receipt_preview,
    courier_receipt_download
)

# from core.dynamic_service_worker_generator import firebase_messaging_sw
from core.views import firebase_messaging_sw
from core.customer import views as customer_views
from core.courier import views as courier_views, apis as courier_apis
from core.courier.apis import update_courier_location, get_courier_location

app_name = 'customer'
app_name = 'courier'

logger = logging.getLogger(__name__)
logger.debug('This is a debug message')

def serve_firebase_messaging_sw(request):
    # Try first in STATIC_ROOT
    file_path = os.path.join(settings.STATIC_ROOT, 'js', 'firebase-messaging-sw.js')

    # If file doesn't exist in STATIC_ROOT, check in STATICFILES_DIRS
    if not os.path.exists(file_path):
        for static_dir in settings.STATICFILES_DIRS:
            alt_path = os.path.join(static_dir, 'js', 'firebase-messaging-sw.js')
            if os.path.exists(alt_path):
                file_path = alt_path
                break

    try:
        with open(file_path, 'rb') as f:
            file_content = f.read()
        return HttpResponse(file_content, content_type='application/javascript')
    except FileNotFoundError:
        # For debugging, return a more helpful error
        error_msg = f"Service worker file not found at {file_path}"
        print(error_msg)  # Print to console for debugging
        return HttpResponse(
            "// Error: Firebase Messaging Service Worker file not found\n"
            "// Please check server logs",
            content_type='application/javascript',
            status=200  # Return 200 instead of 500 to avoid browser errors
        )

customer_urlpatterns = [
    path('', customer_views.home, name='home'),
    path('profile/', customer_views.profile_page, name='profile'),
    path('payment_method/', customer_views.payment_method_page, name='payment_method'),
    path('create_job/', customer_views.create_job_page, name='create_job'),

    path('become-courier/', customer_views.become_courier, name='become_courier'),

    path('jobs/current/', customer_views.current_jobs_page, name='current_jobs'),
    path('jobs/archived/', customer_views.archived_jobs_page, name='archived_jobs'),
    path('jobs/<job_id>/', customer_views.job_page, name="job"),

    path('jobs/<uuid:job_id>/track/', customer_views.job_tracking_page, name='job_tracking'),

    path('couriers/<int:courier_id>/', customer_views.courier_profile, name='courier_profile'),

    path('jobs/<job_id>/confirm/', customer_views.confirm_delivery, name='confirm_delivery'),
    path('jobs/<job_id>/report-not-received/', customer_views.report_not_received, name='report_not_received'),

    path('jobs/<uuid:job_id>/review/', customer_views.submit_courier_review, name='submit_courier_review'),

    path('jobs/<job_id>/receipt/', customer_receipt_preview, name='receipt_preview'),
    path('jobs/<job_id>/receipt/download/', customer_receipt_download, name='receipt_download'),
]

courier_urlpatterns = [
    path('', courier_views.home, name='home'),
    path('verification/', courier_views.verification_page, name='verification'),
    path('verification/status/', courier_views.verification_status_page, name='verification_status'),
    path('jobs/available/', courier_views.available_jobs_page, name='available_jobs'),
    path('jobs/available/<id>/', courier_views.available_job_page, name='available_job'),
    path('jobs/current/', courier_views.current_job_page, name='current_job'),
    path('jobs/current/<id>/take_photo/', courier_views.current_job_take_photo_page, name='current_job_take_photo'),
    path('jobs/complete/', courier_views.job_complete_page, name='job_complete'),
    path('jobs/archived/', courier_views.archived_jobs_page, name='archived_jobs'),
    path('profile/', courier_views.profile_page, name='profile'),
    path('update-profile-photo/', courier_views.update_profile_photo, name='update_profile_photo'),
    path('edit-profile/', courier_views.edit_profile, name='edit_profile'),
    path('public-profile/', courier_views.public_profile, name='public_profile'),

    path('verification-details/', courier_views.verification_details, name='verification_details'),
    path('edit-bio/', courier_views.edit_bio, name='edit_bio'),
    path('edit-languages/', courier_views.edit_languages, name='edit_languages'),
    path('reviews/', courier_views.all_reviews, name='all_reviews'),


    path('payout_method/', courier_views.payout_method_page, name='payout_method'),

    path('jobs/api/available/', courier_apis.available_jobs_api, name='available_jobs_api'),
    path('jobs/api/current/<uuid:job_id>/update/', courier_apis.current_job_update_api, name='current_job_update_api'),
    path('api/fcm-token/update/', courier_apis.fcm_token_update_api, name='fcm_token_update_api'),

    path('jobs/<job_id>/confirm/', customer_views.confirm_delivery, name='confirm_delivery'),

    path('jobs/<job_id>/receipt/', courier_receipt_preview, name='receipt_preview'),
    path('jobs/<job_id>/receipt/download/', courier_receipt_download, name='receipt_download'),
]

api_urlpatterns = [
    path('job/courier_location/<uuid:job_id>/', get_courier_location, name='get_courier_location'),
    path('update_courier_location/', update_courier_location, name='update_courier_location'),

]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', core_views.home, name='home'),
    path('health/', core_views.health_check, name='health_check'),

    path('sign-in/', auth_views.LoginView.as_view(template_name="sign_in.html"), name='login'),
    path('sign-out/', auth_views.LogoutView.as_view(next_page="/"), name='logout'),
    path('sign-up/', core_views.sign_up, name='sign_up'),

    path('customer/', include((customer_urlpatterns, 'customer'))),
    path('courier/', include((courier_urlpatterns, 'courier'))),
    path('api/', include((api_urlpatterns, 'api'))),

    path('api/job/courier_location/<uuid:job_id>/', courier_apis.get_courier_location, name='get_courier_location'),

    path('save-device-token/', core_views.save_device_token, name='save_device_token'),
    path('firebase-messaging-sw.js', firebase_messaging_sw, name='firebase-messaging-sw'),

    path('offline/', core_views.offline_page, name='offline'),
    path('service-worker.js', TemplateView.as_view(
    template_name="js/service-worker.js",
    content_type='application/javascript',
), name='service-worker'),
]

# Down below code Should always used in DEVELOPER MODE
if settings.DEBUG or getattr(settings, 'SERVE_MEDIA', False):
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
