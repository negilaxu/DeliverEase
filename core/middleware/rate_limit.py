from django.core.cache import cache
from django.http import HttpResponse

class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limit = 100  # requests
        self.time_period = 60  # seconds

    def __call__(self, request):
        # Skip rate limiting for authenticated users
        if request.user.is_authenticated:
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
