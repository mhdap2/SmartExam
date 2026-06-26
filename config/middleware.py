from django.http import HttpResponseNotFound
import logging

logger = logging.getLogger(__name__)

class BlockNamedPathsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/__named__/'):
            logger.warning('Legacy "__named__" request allowed (temporary): %s', request.path)
        return self.get_response(request)