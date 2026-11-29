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
    from owtf.managers.poutput import update_poutput


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Model.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        db.add_all(
            [
                PluginOutput(
                    target_id=1,
                    plugin_key="passive@test",
                    plugin_group="web",
                    plugin_type="passive",
                    plugin_code="test",
                    user_rank=4,
                    owtf_rank=3,
                    user_notes="old note",
                ),
                PluginOutput(
                    target_id=2,
                    plugin_key="passive@test",
                    plugin_group="web",
                    plugin_type="passive",
                    plugin_code="test",
                    user_rank=5,
                    user_notes="other target",
                ),
            ]
        )
        db.commit()
        yield db
    engine.dispose()


@pytest.mark.parametrize("value", ["", [""]])
def test_clear_notes_without_changing_severity_or_other_target(session, value):
    update_poutput(session, "web", "passive", "test", {"user_notes": value}, target_id=1)
    session.expire_all()
    row = session.query(PluginOutput).filter_by(target_id=1).one()
    assert row.user_notes == ""
    assert (row.user_rank, row.owtf_rank) == (4, 3)
    assert session.query(PluginOutput).filter_by(target_id=2).one().user_notes == "other target"


@pytest.mark.parametrize("value", [0, "0", ["0"]])
def test_mark_passing_with_zero_rank(session, value):
    update_poutput(session, "web", "passive", "test", {"user_rank": value}, target_id=1)
    session.expire_all()
    row = session.query(PluginOutput).filter_by(target_id=1).one()
    assert (row.user_rank, row.owtf_rank) == (0, -1)
    assert row.user_notes == "old note"
    assert session.query(PluginOutput).filter_by(target_id=2).one().user_rank == 5


def test_omitted_fields_keep_saved_values(session):
    update_poutput(session, "web", "passive", "test", {}, target_id=1)
    row = session.query(PluginOutput).filter_by(target_id=1).one()
    assert (row.user_notes, row.user_rank, row.owtf_rank) == ("old note", 4, 3)
