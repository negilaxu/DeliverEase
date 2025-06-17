from django.core.cache import cache
from functools import wraps
from django.conf import settings

def cache_key_prefix():
    return getattr(settings, 'CACHE_KEY_PREFIX', 'deliverease')

def cache_response(timeout=300):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Generate cache key
            cache_key = f"{cache_key_prefix()}:{request.path}:{request.user.id}"

            # Try to get from cache
            response = cache.get(cache_key)
            if response is None:
                # If not in cache, get response from view
                response = view_func(request, *args, **kwargs)
                # Store in cache
                cache.set(cache_key, response, timeout)

            return response
        return _wrapped_view
    return decorator

def invalidate_cache_pattern(pattern):
    """Invalidate all cache keys matching the given pattern"""
    keys = cache.keys(f"{cache_key_prefix()}:{pattern}:*")
    if keys:
        cache.delete_many(keys)
