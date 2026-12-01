from unittest import mock

import pytest

from owtf.models.command import Command  # noqa: F401
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput  # noqa: F401
from owtf.models.session import Session  # noqa: F401
from owtf.models.test_group import TestGroup as _TestGroup  # noqa: F401
from owtf.models.transaction import Transaction
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401


@pytest.mark.parametrize("binary", [False, None])
def test_missing_text_body_can_be_loaded(binary):
    row = Transaction(
        id=1,
        url="https://example.test",
        method="GET",
        response_status="204 No Content",
        time=0.1,
        binary_response=binary,
        response_body=None,
    )
    with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
        from owtf.managers.transaction import get_transaction
    loaded = get_transaction(row)
    assert loaded.get_raw_response_body == ""
    assert loaded.response_size == 0


def test_present_text_body_is_preserved():
    row = Transaction(
        id=1,
        url="https://example.test",
        method="GET",
        response_status="200 OK",
        time=0.1,
        binary_response=False,
        response_body="hello",
    )
    with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
        from owtf.managers.transaction import get_transaction
    assert get_transaction(row).get_raw_response_body == "hello"
