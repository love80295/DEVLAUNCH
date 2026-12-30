from django.urls import path

from . import views


urlpatterns = [
    # The project adds the /api/ prefix to this route.
    path('health/', views.health_check, name='health_check'),
]
