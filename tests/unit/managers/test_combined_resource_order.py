from unittest.mock import Mock, patch

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from owtf.models.resource import Resource


@pytest.mark.parametrize(
    "types, expected", [(["z", "a"], ["Run", "Helper", "ExtractURLs"]), (["z"], ["Run", "ExtractURLs"]), ([], [])]
)
def test_combined_resources_follow_insertion_order(types, expected):
    engine = create_engine("sqlite:///:memory:")
    Resource.__table__.create(engine)
    with sessionmaker(bind=engine)() as session:
        session.execute(text("CREATE INDEX resource_type_test ON resources (resource_type)"))
        session.add_all(
            [
                Resource(id=1, resource_type="z", resource_name="Run", resource="scan"),
                Resource(id=2, resource_type="a", resource_name="Helper", resource="helper"),
                Resource(id=3, resource_type="z", resource_name="ExtractURLs", resource="extract"),
            ]
        )
        session.commit()
        with patch("owtf.db.session.get_scoped_session", return_value=Mock()):
            from owtf.managers.resource import get_raw_resource_list
        assert [row[0] for row in get_raw_resource_list(session, types)] == expected
    engine.dispose()
