import json
import os
import tempfile
import unittest
from types import SimpleNamespace

from owtf.proxy.interceptor_manager import InterceptorManager
from owtf.proxy.interceptors import BodyModifier, DelayInjector, HeaderModifier, URLRewriter


class TestInterceptorSetConfig(unittest.TestCase):
    """set_config() only replaced the config dictionary, while the interceptors
    read their settings from attributes set in __init__. A new configuration was
    reported by get_config() but never applied to any traffic.
    """

    def test_header_modifier_applies_new_config(self):
        interceptor = HeaderModifier(headers_to_add={"X-Old": "1"})
        interceptor.set_config(
            {"headers_to_add": {"X-New": "2"}, "headers_to_remove": ["Server"], "headers_to_modify": {"Accept": "*/*"}}
        )

        request = interceptor.modify_request(SimpleNamespace(headers={"Server": "nginx", "Accept": "text/html"}))

        self.assertEqual(request.headers, {"X-New": "2", "Accept": "*/*"})

    def test_body_modifier_applies_new_config(self):
        interceptor = BodyModifier()
        interceptor.set_config({"search_replace": {"foo": "bar"}, "body_append": "!"})

        response = interceptor.modify_response(SimpleNamespace(headers={"Content-Type": "text/html"}, body="foo"))

        self.assertEqual(response.body, "bar!")

    def test_url_rewriter_applies_new_config(self):
        interceptor = URLRewriter()
        interceptor.set_config({"path_modifications": {"/v1/": "/v2/"}})

        request = interceptor.modify_request(SimpleNamespace(url="http://example.com/v1/users"))

        self.assertEqual(request.url, "http://example.com/v2/users")

    def test_delay_injector_applies_new_config(self):
        interceptor = DelayInjector(request_delay=5)
        interceptor.set_config({"request_delay": None, "response_delay": 2, "jitter": True})

        self.assertIsNone(interceptor.request_delay)
        self.assertEqual(interceptor.response_delay, 2)
        self.assertTrue(interceptor.jitter)

    def test_partial_config_keeps_other_settings(self):
        interceptor = HeaderModifier(headers_to_add={"X-Old": "1"})
        interceptor.set_config({"headers_to_remove": ["Server"]})

        self.assertEqual(interceptor.headers_to_add, {"X-Old": "1"})
        self.assertEqual(interceptor.get_config()["headers_to_add"], {"X-Old": "1"})

    def test_unknown_keys_do_not_overwrite_attributes(self):
        interceptor = HeaderModifier()
        interceptor.set_config({"name": "other", "modify_request": None})

        self.assertEqual(interceptor.name, "Header Modifier")
        self.assertTrue(callable(interceptor.modify_request))

    def test_saved_config_is_applied_after_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "interceptor_config.json")
            saved = {"interceptors": [{"id": "Header Modifier", "config": {"headers_to_add": {"X-Saved": "yes"}}}]}
            with open(path, "w") as f:
                json.dump(saved, f)

            manager = InterceptorManager(config_file=path)

        request = manager.intercept_request(SimpleNamespace(headers={}, url="http://example.com/"))

        self.assertEqual(request.headers, {"X-Saved": "yes"})


if __name__ == "__main__":
    unittest.main()
