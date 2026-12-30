from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import LoginSerializer, RegisterSerializer


# Check CSRF on the inherited POST method even when the visitor is anonymous.
@method_decorator(csrf_protect, name='post')
class RegisterView(CreateAPIView):
    # DRF validates and saves through the serializer, then returns its public fields.
    serializer_class = RegisterSerializer

    # Anyone can sign up. Ignore stale credentials instead of trying to log in.
    authentication_classes = []
    permission_classes = [AllowAny]

    # Use the registration rate in settings only for actual signup attempts.
    throttle_scope = 'register'

    def get_throttles(self):
        if self.request.method == 'POST':
            return [ScopedRateThrottle()]
        return []

    def options(self, request, *args, **kwargs):
        # Keep DRF's metadata and let clients get a CSRF token before posting.
        # Django sends the matching cookie with this response.
        response = super().options(request, *args, **kwargs)
        response['X-CSRFToken'] = get_token(request)
        return response


class LoginThrottle(AnonRateThrottle):
    # Keep login attempts separate from the registration counter for this IP.
    scope = 'login'

    def parse_rate(self, rate):
        # DRF's default parser only accepts one time unit. Convert 15min to seconds.
        attempts, window = rate.split('/')
        minutes = int(window.removesuffix('min'))
        return int(attempts), minutes * 60


class LoginView(TokenObtainPairView):
    # Visitors can log in even if they send an expired bearer token.
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    def get_throttles(self):
        # Fetching a CSRF token should not use a login attempt.
        if self.request.method == 'POST':
            return [LoginThrottle()]
        return []

    def options(self, request, *args, **kwargs):
        # Use the same anonymous CSRF exchange as registration.
        response = super().options(request, *args, **kwargs)
        response['X-CSRFToken'] = get_token(request)
        return response

    @method_decorator(csrf_protect)
    def post(self, request, *args, **kwargs):
        # Simple JWT handles credentials and tokens. Only a successful login
        # reaches the next line, where we replace the previous CSRF secret.
        response = super().post(request, *args, **kwargs)
        rotate_token(request)
        response['X-CSRFToken'] = get_token(request)
        response['Cache-Control'] = 'no-store'
        return response
