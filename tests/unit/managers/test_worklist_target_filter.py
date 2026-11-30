from unittest import mock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from owtf.db.model_base import Model
from owtf.models.command import Command  # noqa: F401
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput  # noqa: F401
from owtf.models.session import Session  # noqa: F401
from owtf.models.target import Target
from owtf.models.test_group import TestGroup as _TestGroup  # noqa: F401
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Model.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        session.add_all(
            [
                Target(id=1, target_url="https://one.example"),
                Target(id=2, target_url="https://two.example"),
                _TestGroup(code="TEST-1", group="web"),
                Plugin(key="passive@TEST-1", code="TEST-1", type="passive", group="web"),
            ]
        )
        session.flush()
        session.add_all(
            [Work(id=1, target_id=1, plugin_key="passive@TEST-1"), Work(id=2, target_id=2, plugin_key="passive@TEST-1")]
        )
        session.commit()
        yield session
    engine.dispose()


@pytest.mark.parametrize("value", [1, "1", ["1"]])
def test_target_filter_accepts_numeric_and_http_values(session, value):
    with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
        from owtf.managers.worklist import worklist_generate_query
    assert [row.id for row in worklist_generate_query(session, {"id": value}).all()] == [1]
