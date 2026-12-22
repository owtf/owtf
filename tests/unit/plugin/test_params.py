"""Regression tests for owtf.plugin.params argument handling."""

from collections import defaultdict
from unittest import mock

# PluginParams() is instantiated at import time and opens a scoped DB
# session; stub that out (same pattern as test_manager_lifecycle) so the
# module can be imported without a database.
with mock.patch("owtf.db.session.get_scoped_session", return_value=mock.MagicMock()):
    from owtf.plugin.params import PluginParams


def _params(raw_args):
    params = PluginParams.__new__(PluginParams)
    params.raw_args = raw_args
    params.session = mock.MagicMock()
    params.no_args = []
    params.init = False
    return params


class TestPluginParamsProcessArgs:
    def test_value_containing_argument_name_is_preserved(self):
        # Previously arg.replace(arg_name, "") stripped every occurrence of
        # the name, turning this value into "http://example.com/?q=".
        params = _params(["TARGET=http://example.com/?q=TARGET"])
        assert params.process_args() is True
        assert params.args["TARGET"] == "http://example.com/?q=TARGET"

    def test_value_containing_equals_signs_is_preserved(self):
        params = _params(["TOKEN=abc==", "EQ=a=b=c", "EMPTY="])
        assert params.process_args() is True
        assert params.args["TOKEN"] == "abc=="
        assert params.args["EQ"] == "a=b=c"
        assert params.args["EMPTY"] == ""

    def test_argument_without_equals_is_an_error(self):
        params = _params(["NOEQUALS"])
        assert params.process_args() is False


class TestPluginParamsSetArgsBasic:
    def test_config_defaulted_value_is_used_in_recorded_args(self):
        # Config-defaulted arguments are carried in all_args but are not in
        # self.args (a defaultdict), so reading self.args[arg_name] used to
        # record "FROM_CONFIG=[]" instead of the defaulted value.
        params = _params([])
        params.args = defaultdict(list, {"A": "1"})
        plugin = {}
        result = params.set_args_basic({"A": "1", "FROM_CONFIG": "cfgval"}, plugin)
        assert result == [{"A": "1", "FROM_CONFIG": "cfgval"}]
        assert plugin["args"] == "A=1 FROM_CONFIG=cfgval"


class TestPluginParamsCheckArgList:
    def test_missing_mandatory_optional_is_rejected_not_crash(self):
        # check_arg_list used to return True here, so get_args() then
        # crashed with KeyError: 'Mandatory'.
        params = _params([])
        plugin = {"type": "web", "file": "x.py"}
        assert params.check_arg_list({"Description": "d"}, plugin) is False
        assert plugin["argError"] is True
        assert params.get_args(mock.MagicMock(), {"Description": "d"}, plugin) == []
