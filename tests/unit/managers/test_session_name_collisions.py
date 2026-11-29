import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from owtf.db.model_base import Model
from owtf.lib.exceptions import DBIntegrityException
from owtf.managers.session import add_session
from owtf.models.command import Command  # noqa: F401
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput  # noqa: F401
from owtf.models.session import Session
from owtf.models.transaction import Transaction  # noqa: F401
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Model.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        yield db
    engine.dispose()


@pytest.mark.parametrize(
    "first,second",
    [
        ("x" * 51, "x" * 51),
        ("x" * 50, "x" * 50 + "different suffix"),
        ("x" * 50 + "first", "x" * 50 + "second"),
    ],
)
def test_colliding_long_names_raise_expected_error_and_keep_session_usable(session, first, second):
    add_session(session, first)
    with pytest.raises(DBIntegrityException):
        add_session(session, second)
    assert session.query(Session).count() == 1
    assert session.query(Session).one().name == "x" * 50
    add_session(session, "another session")
    assert session.query(Session).count() == 2
    assert Session.get_active(session) == session.query(Session).filter_by(name="another session").one().id


def test_distinct_names_with_shared_short_prefix_remain_distinct(session):
    add_session(session, "shared-one")
    add_session(session, "shared-two")
    assert session.query(Session).count() == 2
