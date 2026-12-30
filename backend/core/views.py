from django.db import DatabaseError, connection
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


# Accept GET requests from monitors without looking up a user or session.
@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def health_check(request):
    """Report whether Django can run a query on PostgreSQL."""
    try:
        # Opening a cursor connects to the default database if needed.
        # The with block closes the cursor even if the query fails.
        with connection.cursor() as cursor:
            # Ask PostgreSQL for a constant without reading or changing any tables.
            cursor.execute('SELECT 1')
    except DatabaseError:
        # Keep connection details and error messages out of the public response.
        return Response(
            {'status': 'unhealthy', 'database': 'disconnected'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    # A successful query means Django and PostgreSQL both responded.
    return Response(
        {'status': 'healthy', 'database': 'connected'},
        status=status.HTTP_200_OK,
    )
