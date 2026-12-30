from django.urls import path

from .views import LoginView, RegisterView


urlpatterns = [
    # as_view() gives Django a callable that handles each registration request.
    path('register/', RegisterView.as_view(), name='register'),
    # The project includes these account routes under /api/auth/.
    path('login/', LoginView.as_view(), name='login'),
]
