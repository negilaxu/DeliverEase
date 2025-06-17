from django.http import JsonResponse
from django.core.exceptions import PermissionDenied
from django.http import Http404
import logging

logger = logging.getLogger(__name__)

def handle_500(request):
    """Handle 500 errors"""
    logger.error('Server Error', exc_info=True)
    return JsonResponse({
        'error': 'Internal server error',
        'message': 'Something went wrong. Please try again later.'
    }, status=500)

def handle_404(request, exception):
    """Handle 404 errors"""
    return JsonResponse({
        'error': 'Not Found',
        'message': 'The requested resource was not found.'
    }, status=404)

def handle_403(request, exception):
    """Handle 403 errors"""
    return JsonResponse({
        'error': 'Permission Denied',
        'message': 'You do not have permission to perform this action.'
    }, status=403)

def handle_400(request, exception):
    """Handle 400 errors"""
    return JsonResponse({
        'error': 'Bad Request',
        'message': str(exception)
    }, status=400)
