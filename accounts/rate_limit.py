import hashlib
import time
from django.core.cache import cache
from django.http import HttpResponse

class SubmissionLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        limits = {'/assistant/': 60, '/contact/': 8, '/rate-amscel/': 8, '/career/': 5, '/investment/': 5, '/account/register/': 5, '/account/login/': 15, '/admin/login/': 15, '/account/review/': 8}
        limit = limits.get(path, 8 if path.startswith('/inspections/') else None)
        if request.method == 'POST' and limit is not None:
            identity = request.META.get('REMOTE_ADDR', 'unknown')
            key = 'submission:' + hashlib.sha256(f'{identity}:{path}:{int(time.time() // 600)}'.encode()).hexdigest()
            cache.add(key, 0, timeout=610)
            try:
                count = cache.incr(key)
            except ValueError:
                cache.add(key, 1, timeout=610)
                count = 1
            if count > limit:
                return HttpResponse('Too many attempts. Please try again later.', status=429, headers={'Retry-After': '600'})
        return self.get_response(request)
