import json

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie

from psql.psqlManager import Manager

WRONG_CREDENTIALS = 'Email or password is wrong'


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


def _client_address(request):
    # Nginx overwrites X-Real-IP with the connecting address. X-Forwarded-For is caller-supplied.
    real_ip = request.headers.get('X-Real-IP', '').strip()
    if real_ip:
        return real_ip
    return request.META.get('REMOTE_ADDR', '')


def _reserve_attempt(manager, request, email):
    """Count this attempt before the password is checked.

    Returns the reserved client and email attempts, or None when either is past the limit.
    """
    window = settings.SIGNIN_WINDOW_SECONDS
    limit = settings.SIGNIN_ATTEMPT_LIMIT
    manager.deleteExpiredAttempts(window)
    client = manager.reserveClientAttempt(_client_address(request), window)
    if client is None or client.attempts > limit:
        return None
    account = manager.reserveEmailAttempt(email, window)
    if account is None or account.attempts > limit:
        return None
    return (client, account)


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
            reserved = _reserve_attempt(manager, request, email)
            if reserved is None:
                return JsonResponse({'detail': WRONG_CREDENTIALS}, status=401)
            profile = manager.authenticate(email, password)
            if profile is None:
                return JsonResponse({'detail': WRONG_CREDENTIALS}, status=401)
            for attempt in reserved:
                manager.releaseAttempt(attempt)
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
