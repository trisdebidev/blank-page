import json

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie

from psql.psqlManager import Manager


def _body(request):
    try:
        body = json.loads(request.body.decode() or '{}')
    except json.JSONDecodeError:
        return None
    return body


def _signed_in(manager, request):
    profile_id = request.session.get('profile_id')
    if not profile_id:
        return None
    profile = manager.getProfile(unique_identifier=profile_id)
    if profile is None:
        request.session.flush()
    return profile


@ensure_csrf_cookie
def session_view(request):
    manager = None
    try:
        manager = Manager()
        if settings.DEBUG:
            manager.ensureTemplateProfile()

        if request.method == 'GET':
            profile = _signed_in(manager, request)
            if profile is None:
                return JsonResponse({'detail': 'Not signed in'}, status=401)
            return JsonResponse(profile.getJSON())

        if request.method == 'POST':
            body = _body(request)
            if body is None:
                return JsonResponse({'detail': 'Invalid JSON'}, status=400)
            email = body.get('email', '')
            password = body.get('password', '')
            if not isinstance(email, str) or not isinstance(password, str) or not email or not password:
                return JsonResponse({'detail': 'Email and password are required'}, status=400)
            profile = manager.authenticate(email, password)
            if profile is None:
                return JsonResponse({'detail': 'Email or password is wrong'}, status=401)
            request.session['profile_id'] = str(profile.unique_identifier)
            return JsonResponse(profile.getJSON())

        if request.method == 'DELETE':
            request.session.flush()
            return HttpResponse(status=204)

        return JsonResponse({'detail': 'Method not allowed'}, status=405)
    except Exception:
        return JsonResponse({'detail': 'Database connection failed'}, status=503)
    finally:
        if manager is not None:
            manager.close()
