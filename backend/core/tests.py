from unittest.mock import patch

from django.db import OperationalError
from rest_framework import status
from rest_framework.test import APITestCase


class HealthCheckTests(APITestCase):
    url = '/api/health/'

    def test_anonymous_get_checks_postgresql(self):
        # Send no credentials and verify the query reaches the test database.
        with self.assertNumQueries(1) as queries:
            response = self.client.get(self.url)

        self.assertEqual(queries[0]['sql'], 'SELECT 1')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {
            'status': 'healthy',
            'database': 'connected',
        })

    def test_database_failure_returns_only_public_status(self):
        # Simulate a failed connection for this request while PostgreSQL stays up.
        with patch('core.views.connection.cursor', side_effect=OperationalError('private error')):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.json(), {
            'status': 'unhealthy',
            'database': 'disconnected',
        })

    def test_unsupported_methods_are_rejected(self):
        # DRF should reject writes before the view queries PostgreSQL.
        for method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            with self.subTest(method=method):
                with self.assertNumQueries(0):
                    response = self.client.generic(method, self.url)
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
