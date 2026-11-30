import pytest

from owtf.config import Config


@pytest.mark.parametrize(
    "first, second", [("old", False), ("old", 0), ("old", None), ("old", []), (1, "new"), (False, "new")]
)
def test_type_changes_keep_only_the_latest_value(first, second):
    config = Config()
    config.set_val("TEST_VALUE", first)
    config.set_val("TEST_VALUE", second)
    assert config.get_val("TEST_VALUE") == second
    key = config.pad_key("TEST_VALUE")
    bucket = "string" if isinstance(second, str) else "other"
    other = "other" if bucket == "string" else "string"
    assert key not in config.config[other]
    assert config.config[bucket][key] == second
    assert config.is_set("TEST_VALUE")
