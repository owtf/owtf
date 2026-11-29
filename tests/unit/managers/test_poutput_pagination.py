from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from owtf.db.model_base import Model
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput
from owtf.models.transaction import Transaction  # noqa: F401
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401

with patch("owtf.db.session.get_scoped_session", return_value=MagicMock()):
    from owtf.managers.poutput import poutput_gen_query


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Model.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        for target in (1, 2):
            for i in range(4):
                db.add(PluginOutput(target_id=target, plugin_key=f"passive@{i}", user_rank=i))
        db.commit()
        yield db
    engine.dispose()


@pytest.mark.parametrize(
    "criteria",
    [
        {"offset": 1, "limit": 2},
        {"offset": "1", "limit": "2"},
        {"offset": ["1"], "limit": ["2"]},
    ],
)
def test_page_bounds_work_for_scalars_and_query_lists(session, criteria):
    original = {key: value[:] if isinstance(value, list) else value for key, value in criteria.items()}
    rows = poutput_gen_query(session, criteria, target_id=1).all()
    assert [row.plugin_key for row in rows] == ["passive@1", "passive@2"]
    assert all(row.target_id == 1 for row in rows)
    assert criteria == original


@pytest.mark.parametrize("limit", [0, "0", ["0"]])
def test_zero_limit_returns_no_rows(session, limit):
    assert poutput_gen_query(session, {"limit": limit}, target_id=1).all() == []


def test_missing_pagination_returns_all_target_rows(session):
    assert len(poutput_gen_query(session, {}, target_id=1).all()) == 4


@pytest.mark.parametrize("criteria", [{"limit": "bad"}, {"offset": "bad"}])
def test_invalid_scalar_pagination_raises_parameter_error(session, criteria):
    from owtf.lib.exceptions import InvalidParameterType

    with pytest.raises(InvalidParameterType):
        poutput_gen_query(session, criteria, target_id=1)
