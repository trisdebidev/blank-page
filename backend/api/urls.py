from django.urls import path

from api.views.health import health_view
from api.views.profiles import profiles_view
from api.views.session import session_view

urlpatterns = [
    path('health/', health_view),
    path('session/', session_view),
    path('profiles/', profiles_view),
]
