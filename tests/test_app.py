import unittest

from service.app import Metrics, is_ready, route


class RouteTests(unittest.TestCase):
    def test_health_endpoint_confirms_process_is_healthy(self):
        response = route("/healthz")
        self.assertEqual(response.status, 200)
        self.assertIn(b'"status": "healthy"', response.body)

    def test_readiness_can_fail_without_failing_liveness(self):
        self.assertTrue(is_ready({"PLATFORM_READY": "true"}))
        self.assertFalse(is_ready({"PLATFORM_READY": "false"}))
        response = route("/readyz", {"PLATFORM_READY": "false"})
        self.assertEqual(response.status, 503)
        self.assertIn(b'"status": "not_ready"', response.body)

    def test_platform_status_exposes_operational_capabilities(self):
        response = route("/api/v1/platform/status")
        self.assertEqual(response.status, 200)
        self.assertIn(b"health_checks", response.body)
        self.assertIn(b"structured_logs", response.body)

    def test_unknown_routes_return_a_machine_readable_error(self):
        response = route("/missing")
        self.assertEqual(response.status, 404)
        self.assertIn(b"route_not_found", response.body)


class MetricsTests(unittest.TestCase):
    def test_metrics_exposes_request_labels_and_error_count(self):
        test_metrics = Metrics()
        test_metrics.record("/healthz", 200)
        test_metrics.record("/readyz", 503)
        output = test_metrics.render()
        self.assertIn('path="/healthz",status="200"} 1', output)
        self.assertIn('path="/readyz",status="503"} 1', output)
        self.assertIn("platform_http_server_errors_total 1", output)


if __name__ == "__main__":
    unittest.main()
