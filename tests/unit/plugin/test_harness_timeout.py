import socket
import time

from owtf.plugin.harness import ErrorResult, TimeoutResult, execute_with_timeout


def test_plugin_cannot_swallow_the_time_limit():
    def plugin(_):
        try:
            time.sleep(2)
        except Exception:
            pass
        return "finished"

    result = execute_with_timeout(plugin, {"code": "X"}, timeout=1, max_retries=0)

    assert isinstance(result, TimeoutResult)


def test_network_timeout_is_an_error_and_is_retried():
    attempts = []

    def plugin(_):
        attempts.append(1)
        raise socket.timeout("network gave up")

    result = execute_with_timeout(plugin, {"code": "X"}, timeout=5, max_retries=2)

    assert isinstance(result, ErrorResult)
    assert len(attempts) == 3
