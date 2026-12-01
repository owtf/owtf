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
        yield session
    engine.dispose()


def test_missing_output_directory_does_not_prevent_target_deletion(session, tmp_path, monkeypatch):
    from owtf.utils import file as file_utils

    monkeypatch.setattr(file_utils, "get_target_dir", lambda url: str(tmp_path / "missing"))
    session.add(Target(id=1, target_url="https://example.test"))
    session.commit()
    with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
        from owtf.managers.target import delete_target
    delete_target(session, id=1)
    assert session.query(Target).count() == 0


def test_existing_output_directory_is_removed(tmp_path, monkeypatch):
    from owtf.utils import file as file_utils

    folder = tmp_path / "target"
    folder.mkdir()
    (folder / "report.txt").write_text("test")
    monkeypatch.setattr(file_utils, "get_target_dir", lambda url: str(folder))
    file_utils.cleanup_target_dirs("https://example.test")
    assert not folder.exists()
