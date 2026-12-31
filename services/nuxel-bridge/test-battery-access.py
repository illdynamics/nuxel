"""Exercise the actual handler with the bridge's offline D-Bus fixture."""

import logging
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

fixture = runpy.run_path(str(Path(__file__).with_name("test-launcher-activation.py")))
api = fixture["load_api"](fixture["REGISTRY"])


class AccessTest(unittest.TestCase):
    def test_only_successful_home_poll_is_quiet(self):
        handler = object.__new__(api.BridgeAPIHandler)
        handler.client_address = ("127.0.0.1", 1234)
        endpoint = "/api/v1/edge-lighting/events?since=1&t=secret"
        for method, path, status, level, expected in [
            ("GET", endpoint, 200, logging.INFO, 0),
            ("GET", endpoint, 200, logging.DEBUG, 1),
            ("GET", endpoint, 403, logging.INFO, 1),
            ("GET", endpoint, 500, logging.INFO, 1),
            ("POST", endpoint, 200, logging.INFO, 1),
            ("POST", "/api/v1/rpc", 200, logging.INFO, 1),
            ("GET", "/api/v1/edge-lighting", 200, logging.INFO, 1),
        ]:
            handler.command = method
            handler.path = path
            handler.requestline = f"{method} {path} HTTP/1.1"
            with patch.object(api.logger, "info") as log:
                api.logger.setLevel(level)
                handler.log_request(status)
                self.assertEqual(log.call_count, expected)
                self.assertNotIn("secret", str(log.call_args))


if __name__ == "__main__":
    unittest.main()
