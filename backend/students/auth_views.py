import json

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods


@require_http_methods(["GET"])
@ensure_csrf_cookie
def auth_status(request):
    if request.user.is_authenticated and request.user.is_staff:
        return JsonResponse({
            "authenticated": True,
            "username": request.user.get_username(),
            "is_staff": request.user.is_staff,
        })
    return JsonResponse({"authenticated": False})


@require_http_methods(["POST"])
def auth_login(request):
    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid login request"}, status=400)

    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    user = authenticate(request, username=username, password=password)
    if user is None or not user.is_staff:
        return JsonResponse(
            {"error": "Invalid administrator credentials"},
            status=401,
        )

    login(request, user)
    return JsonResponse({
        "authenticated": True,
        "username": user.get_username(),
        "is_staff": user.is_staff,
    })


@require_http_methods(["POST"])
def auth_logout(request):
    logout(request)
    return JsonResponse({"authenticated": False})
