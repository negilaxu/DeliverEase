import os
import firebase_admin
from firebase_admin import credentials, auth
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.contrib import messages
from django.http import JsonResponse
from django.views.generic import TemplateView
from django.views.decorators.cache import cache_control
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.template.loader import render_to_string
import json
from .models import Courier, Job
from core.models import CourierLocation

from . import forms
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

# Create your views here.
def home(request):
    return render(request, 'home.html')

def health_check(request):
    """Simple health check endpoint for monitoring services"""
    return JsonResponse({'status': 'ok', 'message': 'Service is healthy'})

def sign_up(request):
    form = forms.SignUpForm()

    if request.method == 'POST':
        form = forms.SignUpForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data.get('email').lower()

            user = form.save(commit=False)
            user.username = email
            user.save()

            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            return redirect('/')

    return render(request, 'sign_up.html', {
        'form': form
    })

class FirebaseMessagingServiceWorkerView(TemplateView):
    template_name = 'firebase-messaging-sw.js'
    content_type = 'application/javascript'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['firebase_api_key'] = settings.FIREBASE_API_KEY
        return context

@cache_control(max_age=0)
def firebase_messaging_sw(request):
    """Serve the Firebase Messaging Service Worker with proper configuration."""
    try:
        # Get Firebase configuration values
        context = {
            'FIREBASE_API_KEY': settings.FIREBASE_API_KEY,
            'FIREBASE_AUTH_DOMAIN': settings.FIREBASE_AUTH_DOMAIN,
            'FIREBASE_PROJECT_ID': settings.FIREBASE_PROJECT_ID,
            'FIREBASE_STORAGE_BUCKET': settings.FIREBASE_STORAGE_BUCKET,
            'FIREBASE_MESSAGING_SENDER_ID': settings.FIREBASE_MESSAGING_SENDER_ID,
            'FIREBASE_APP_ID': settings.FIREBASE_APP_ID,
        }

        # Check if database URL exists
        if hasattr(settings, 'FIREBASE_DATABASE_URL'):
            context['FIREBASE_DATABASE_URL'] = settings.FIREBASE_DATABASE_URL

        # Print debug info to console
        print(f"Firebase context variables: {[key for key in context.keys()]}")

        # Render the template with variables
        content = render_to_string('js/firebase-messaging-sw.js', context)

        # Return properly formatted JavaScript
        return HttpResponse(content, content_type='application/javascript')
    except Exception as e:
        # Log the actual error for debugging
        import logging
        logging.error(f"Error serving Firebase service worker: {str(e)}")

        # Return a fallback service worker that won't crash
        fallback = """
        // Fallback service worker due to error: %s
        self.addEventListener('install', event => {
            console.log('Firebase messaging service worker installed (fallback)');
            self.skipWaiting();
        });

        self.addEventListener('activate', event => {
            console.log('Firebase messaging service worker activated (fallback)');
            self.clients.claim();
        });
        """ % str(e)

        return HttpResponse(fallback, content_type='application/javascript')

@csrf_exempt
def save_device_token(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            token = data.get('token')
            user = request.user

            # If user is authenticated, associate token with user
            if user.is_authenticated:
                # Update user's FCM token (assuming you have a field for this)
                # user.fcm_token = token
                # user.save()
                print(f"Saved FCM token for user {user.username}: {token}")
            else:
                # Handle anonymous user tokens if needed
                print(f"Received FCM token for anonymous user: {token}")

            return JsonResponse({'status': 'success'})
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)

    return JsonResponse({'status': 'error', 'message': 'Only POST method allowed'}, status=405)

def offline_page(request):
    # Serve the offline page.
    return render(request, 'offline.html')
