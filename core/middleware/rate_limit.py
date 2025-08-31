from django.core.cache import cache
from django.http import HttpResponse
from django.conf import settings

class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # Use different rate limits for production vs development
        if settings.DEBUG:
            self.rate_limit = 100  # requests
            self.time_period = 60  # seconds
        else:
            self.rate_limit = 300  # Higher limit for production
            self.time_period = 60  # seconds

    def __call__(self, request):
        # Skip rate limiting for authenticated users
        if request.user.is_authenticated:
            return self.get_response(request)

        # Skip rate limiting for health check endpoints
        if request.path in ['/', '/health/', '/health-check/']:
            return self.get_response(request)

        # Skip rate limiting for Render health checks (based on user agent)
        user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        if 'render' in user_agent or 'health' in user_agent or 'monitor' in user_agent:
            return self.get_response(request)

        # Skip rate limiting for internal monitoring IPs
        remote_addr = request.META.get('REMOTE_ADDR', '')
        if remote_addr.startswith('10.') or remote_addr.startswith('172.') or remote_addr.startswith('192.168.'):
            return self.get_response(request)

        # Get client IP
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')

        # Create cache key
        cache_key = f'rate_limit_{ip}'

        # Get current requests count
        requests = cache.get(cache_key, 0)

        if requests >= self.rate_limit:
            return HttpResponse('Rate limit exceeded', status=429)

        # Increment request count
        cache.set(cache_key, requests + 1, self.time_period)

        return self.get_response(request)
