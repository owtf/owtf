from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from owtf.db.model_base import Model
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput  # noqa: F401
from owtf.models.transaction import Transaction
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401

with patch("owtf.db.session.get_scoped_session", return_value=MagicMock()):
    from owtf.managers.transaction import get_all_transactions_dicts


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Model.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        for target in (1, 2):
            for i in range(3):
                db.add(
                    Transaction(
                        target_id=target,
                        url=f"http://example.test/{i}",
                        method="GET",
                        local_timestamp=datetime(2026, 1, 1, 0, 0, i),
                        raw_request="GET / HTTP/1.1",
                        response_headers="Content-Type: text/plain",
                        response_body="hello",
                        binary_response=False,
                    )
                )
        db.commit()
        yield db
    engine.dispose()


@pytest.mark.parametrize("raw", [False, True])
def test_transaction_dicts_keep_target_filters_and_raw_data_option(session, raw):
    rows = get_all_transactions_dicts(session, {"url": "http://example.test/1"}, target_id=1, include_raw_data=raw)
    assert len(rows) == 1
    row = rows[0]
    assert row["target_id"] == 1
    assert row["url"] == "http://example.test/1"
    assert row["local_timestamp"] == "01-01 00:00:01"
    for key in ("raw_request", "response_headers", "response_body"):
        assert (key in row) is raw
    if raw:
        assert row["response_body"] == "hello"


def test_transaction_dicts_respect_query_page_bounds(session):
    rows = get_all_transactions_dicts(session, {"offset": ["1"], "limit": ["1"]}, target_id=1)
    assert len(rows) == 1
    assert rows[0]["target_id"] == 1


def test_transaction_dicts_return_empty_list_for_no_matches(session):
    assert get_all_transactions_dicts(session, {"method": "POST"}, target_id=1) == []
