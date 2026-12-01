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
from owtf.models.test_group import TestGroup as _TestGroup  # noqa: F401
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Model.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        yield session
    engine.dispose()


def manager():
    with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
        from owtf.managers import session as manager
    return manager


def test_deleting_active_session_selects_a_remaining_session(session):
    session.add_all([Session(id=1, name="active", active=True), Session(id=2, name="other", active=False)])
    session.commit()
    manager().delete_session(session, 1)
    assert Session.get_active(session) == 2


def test_deleting_inactive_session_preserves_active_session(session):
    session.add_all([Session(id=1, name="active", active=True), Session(id=2, name="other", active=False)])
    session.commit()
    manager().delete_session(session, 2)
    assert Session.get_active(session) == 1


def test_startup_recovers_existing_sessions_without_an_active_one(session):
    session.add_all([Session(id=1, name="one", active=False), Session(id=2, name="two", active=False)])
    session.commit()
    manager()._ensure_default_session(session)
    assert Session.get_active(session) == 1
    assert session.query(Session).count() == 2


def test_deleting_last_session_creates_an_active_default(session):
    session.add(Session(id=1, name="last", active=True))
    session.commit()
    manager().delete_session(session, 1)
    assert session.query(Session).count() == 1
    assert Session.get_active(session) is not None
