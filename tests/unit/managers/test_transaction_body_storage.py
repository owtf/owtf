import base64
from types import SimpleNamespace
from unittest import mock

import pytest

from owtf.models.command import Command  # noqa: F401
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput  # noqa: F401
from owtf.models.session import Session  # noqa: F401
from owtf.models.test_group import TestGroup as _TestGroup  # noqa: F401
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401


def make_transaction(body):
    return SimpleNamespace(
        get_raw_response_body=body,
        url="https://example.test",
        in_scope=True,
        method="GET",
        data="",
        time="0.1",
        time_human="100ms",
        local_timestamp=None,
        get_raw_request="GET /",
        get_status="200 OK",
        get_response_headers="Content-Type: text/plain",
        get_session_tokens=lambda: {},
    )


@pytest.mark.parametrize(
    "body, expected, binary, size",
    [
        (b"hello", "hello", False, 5),
        ("snowman \u2603", "snowman \u2603", False, 11),
        (b"\xff\x00", "/wA=", True, 2),
        (b"", "", False, 0),
        (None, "", False, 0),
    ],
)
def test_response_body_survives_model_conversion(body, expected, binary, size):
    with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
        from owtf.managers.transaction import get_transaction_model
    result = get_transaction_model(make_transaction(body))
    assert result.response_body == expected
    assert result.binary_response is binary
    assert result.response_size == size
    if binary:
        assert base64.b64decode(result.response_body) == body


def test_body_read_errors_are_not_silently_converted_to_empty_models():
    class BrokenTransaction(SimpleNamespace):
        @property
        def get_raw_response_body(self):
            raise RuntimeError("response read failed")

    values = vars(make_transaction(b"")).copy()
    values.pop("get_raw_response_body")
    with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
        from owtf.managers.transaction import get_transaction_model
    with pytest.raises(RuntimeError, match="response read failed"):
        get_transaction_model(BrokenTransaction(**values))
