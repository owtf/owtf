import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from owtf.db.model_base import Model
from owtf.managers.config import config_gen_query
from owtf.managers.session import session_generate_query
from owtf.models.command import Command  # noqa: F401
from owtf.models.config import Config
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
        db.add_all(
            [
                Config(key="edited", dirty=True),
                Config(key="default", dirty=False),
                Session(name="active", active=True),
                Session(name="inactive", active=False),
            ]
        )
        db.commit()
        yield db
    engine.dispose()


@pytest.mark.parametrize(
    "query,field,model",
    [
        (config_gen_query, "dirty", Config),
        (session_generate_query, "active", Session),
    ],
)
@pytest.mark.parametrize(
    "value,expected",
    [
        (False, False),
        (0, False),
        ("false", False),
        (["false"], False),
        (True, True),
        ("true", True),
        (["true"], True),
    ],
)
def test_boolean_filters_accept_scalar_and_query_list_values(session, query, field, model, value, expected):
    criteria = {field: value}
    rows = query(session, criteria).all()
    assert len(rows) == 1
    assert getattr(rows[0], field) is expected
    assert criteria == {field: value}


@pytest.mark.parametrize(
    "query,field",
    [
        (config_gen_query, "dirty"),
        (session_generate_query, "active"),
    ],
)
@pytest.mark.parametrize("value", [None, "", []])
def test_empty_boolean_criteria_do_not_filter(session, query, field, value):
    assert len(query(session, {field: value}).all()) == 2


@pytest.mark.parametrize("query", [config_gen_query, session_generate_query])
def test_missing_boolean_criteria_do_not_filter(session, query):
    assert len(query(session, {}).all()) == 2
