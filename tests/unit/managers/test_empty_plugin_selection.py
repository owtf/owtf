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


@pytest.mark.parametrize("field", ["type", "group", "code", "name"])
def test_explicit_empty_selection_returns_no_plugins(session, field):
    session.add(_TestGroup(code="TEST-1", group="web"))
    session.add(Plugin(key="passive@TEST-1", code="TEST-1", name="Test", type="passive", group="web"))
    session.commit()
    from owtf.managers.plugin import get_all_plugin_dicts

    assert get_all_plugin_dicts(session, {field: []}) == []


def test_omitted_filter_still_returns_all_plugins(session):
    session.add(_TestGroup(code="TEST-1", group="web"))
    session.add(Plugin(key="passive@TEST-1", code="TEST-1", name="Test", type="passive", group="web"))
    session.commit()
    from owtf.managers.plugin import get_all_plugin_dicts

    assert len(get_all_plugin_dicts(session)) == 1
    assert len(get_all_plugin_dicts(session, {"type": "passive"})) == 1
