import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from owtf.api.handlers.config import ConfigurationHandler
from owtf.lib.exceptions import APIError, InvalidConfigurationReference


def test_multiple_configuration_updates_return_one_json_document():
    writes = []
    handler = SimpleNamespace(
        request=SimpleNamespace(arguments={"FIRST": ["one"], "SECOND": ["two"]}),
        session=object(),
        success=lambda data: writes.append(json.dumps({"status": "success", "data": data})),
    )
    with patch("owtf.api.handlers.config.update_config_val") as update:
        ConfigurationHandler.patch(handler)
    assert update.call_count == 2
    assert json.loads("".join(writes)) == {"status": "success", "data": None}


def test_invalid_configuration_does_not_write_success():
    handler = SimpleNamespace(request=SimpleNamespace(arguments={"INVALID": ["x"]}), session=object(), success=Mock())
    with patch("owtf.api.handlers.config.update_config_val", side_effect=InvalidConfigurationReference("missing")):
        with pytest.raises(APIError):
            ConfigurationHandler.patch(handler)
    handler.success.assert_not_called()


def test_later_invalid_setting_does_not_send_a_premature_success():
    handler = SimpleNamespace(
        request=SimpleNamespace(arguments={"FIRST": ["one"], "INVALID": ["x"]}),
        session=object(),
        success=Mock(),
    )
    with patch(
        "owtf.api.handlers.config.update_config_val", side_effect=[None, InvalidConfigurationReference("missing")]
    ):
        with pytest.raises(APIError):
            ConfigurationHandler.patch(handler)
    handler.success.assert_not_called()
