from pathlib import Path

from django.http import JsonResponse

from psql.psqlManager import Manager

_VERSION_FILE = Path(__file__).resolve().parents[2] / 'VERSION'


def template_version():
    return _VERSION_FILE.read_text(encoding='utf-8').strip()


def health_view(request):
    if request.method != 'GET':
        return JsonResponse({'detail': 'Method not allowed'}, status=405)

    manager = None
    try:
        manager = Manager()
        row = manager.ping()
    except Exception:
        return JsonResponse({'status': 'unavailable'}, status=503)
    finally:
        if manager is not None:
            manager.close()

    if row is None:
        return JsonResponse({'status': 'unavailable'}, status=503)
    return JsonResponse({
        'status': 'ok',
        'database': row['database'],
        'version': template_version(),
    })
