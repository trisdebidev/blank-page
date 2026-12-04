from django.http import JsonResponse

from psql.psqlManager import Manager


def profiles_view(request):
    if request.method != 'GET':
        return JsonResponse({'detail': 'Method not allowed'}, status=405)
    if not request.session.get('profile_id'):
        return JsonResponse({'detail': 'Not signed in'}, status=401)

    manager = Manager()
    try:
        profiles = [profile.getJSON() for profile in manager.getProfiles()]
    finally:
        manager.close()
    return JsonResponse({'profiles': profiles})
