from django.conf import settings
from django.http import HttpResponseNotFound


class NgrokCallbackOnlyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            settings.NGROK_HOST
            and request.get_host().split(":")[0] == settings.NGROK_HOST
            and request.path != "/students/mpesa/callback/"
        ):
            return HttpResponseNotFound()

        return self.get_response(request)
