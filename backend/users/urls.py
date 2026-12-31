from django.urls import path

from .views import LoginView, LogoutView, ProfileView, RefreshView, RegisterView


urlpatterns = [
    # as_view() gives Django a callable that handles each registration request.
    path('register/', RegisterView.as_view(), name='register'),
    # The project includes these account routes under /api/auth/.
    path('login/', LoginView.as_view(), name='login'),
    # Refresh can renew expired access. Logout requires the owner's live access token.
    path('token/refresh/', RefreshView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    # GET and PATCH use the account identified by the bearer token.
    path('profile/', ProfileView.as_view(), name='profile'),
]
