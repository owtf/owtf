"""
Regression tests for CLI --only / --except filtering in PluginRunner.on_start()
and PluginRunner.chosen_plugin() / process_plugin() (GitHub issue #1562).
"""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest


def _get_runner_class():
    """Import PluginRunner without opening a real PostgreSQL connection."""
    with patch("owtf.db.session.get_db_engine", return_value=MagicMock()):
        from owtf.plugin.runner import PluginRunner

    return PluginRunner


def _make_plugin(code, name, title=None, group="web", plugin_type="active"):
    return {
        "code": code,
        "name": name,
        "title": title or name,
        "key": f"{plugin_type}@{code}",
        "group": group,
        "type": plugin_type,
        "file": f"{name}.py",
        "start": None,
    }


WEB_WVS_001 = _make_plugin("OWTF-WVS-001", "Arachni_Unauthenticated", "Arachni Unauthenticated")
WEB_WVS_002 = _make_plugin("OWTF-WVS-002", "W3AF_Unauthenticated", "W3AF Unauthenticated")
WEB_WVS_006 = _make_plugin("OWTF-WVS-006", "Skipfish_Unauthenticated", "Skipfish Unauthenticated")
NET_NET_001 = _make_plugin("OWTF-NET-001", "Port_Scanner", "Port Scanner", group="network", plugin_type="active")
ALL_PLUGINS = [WEB_WVS_001, WEB_WVS_002, WEB_WVS_006, NET_NET_001]


def _build_args(only_plugins=None, except_plugins=None, plugin_group="web"):
    return {
        "force_overwrite": False,
        "plugin_group": plugin_group,
        "port_waves": "10,100,1000",
        "Simulation": False,
        "scope": ["https://example.com"],
        "only_plugins": only_plugins,
        "except_plugins": except_plugins,
        "plugin_type": ["active"],
    }


def _plugins_for_group(session=None, plugin_group=None):
    if plugin_group is None:
        return list(ALL_PLUGINS)
    return [plugin for plugin in ALL_PLUGINS if plugin["group"] == plugin_group]


def _init_runner_via_on_start(only_plugins=None, except_plugins=None, plugin_group="web"):
    PluginRunner = _get_runner_class()
    session = MagicMock(name="runner_session")
    args = _build_args(
        only_plugins=only_plugins,
        except_plugins=except_plugins,
        plugin_group=plugin_group,
    )
    with (
        patch("owtf.plugin.runner.get_scoped_session", return_value=session),
        patch("owtf.plugin.runner.Scanner", return_value=MagicMock()),
        patch("owtf.plugin.runner.get_plugins_by_group", side_effect=_plugins_for_group),
    ):
        runner = PluginRunner()
        try:
            runner.on_start("cli", args=args)
        except Exception:
            from owtf.utils.signals import owtf_start

            owtf_start.disconnect(runner.handle_signal)
            raise
    return runner, session


def _disconnect_runner(runner):
    from owtf.utils.signals import owtf_start

    owtf_start.disconnect(runner.handle_signal)


def _run_process_plugin(runner, session, plugin, tmp_path):
    start = datetime(2026, 1, 1, 12, 0, 0)
    end = start + timedelta(seconds=1)
    runner.timer = MagicMock()
    runner.timer.get_start_date_time.return_value = start
    runner.timer.get_end_date_time.return_value = end
    metrics = MagicMock(name="metrics")
    plugin_copy = dict(plugin)
    with (
        patch("owtf.managers.poutput.plugin_already_run", return_value=False),
        patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]),
        patch.object(runner, "run_plugin", return_value={"status": "success"}) as mock_run,
        patch.object(runner, "rank_plugin", return_value=-1),
        patch.object(runner, "get_plugin_output_dir", return_value=str(tmp_path)),
        patch("owtf.plugin.runner.get_output_dir_target", return_value=str(tmp_path)),
        patch("owtf.plugin.runner.target_manager.get_target_url", return_value="https://example.com"),
        patch("owtf.plugin.runner.get_metrics", return_value=metrics),
        patch("owtf.plugin.runner.save_plugin_output"),
    ):
        result = runner.process_plugin(session=session, plugin_dir="/plugins/web", plugin=plugin_copy)
    return result, mock_run


def test_on_start_no_filters_allows_all_eligible_plugins(tmp_path):
    runner, session = _init_runner_via_on_start(only_plugins=None, except_plugins=None, plugin_group="web")
    try:
        assert runner.only_plugins_list == []
        assert runner.except_plugins_list == []
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_001) is True
            assert runner.chosen_plugin(session, WEB_WVS_006) is True

        result_one, mock_run_one = _run_process_plugin(runner, session, WEB_WVS_001, tmp_path)
        result_six, mock_run_six = _run_process_plugin(runner, session, WEB_WVS_006, tmp_path)
        assert result_one == {"status": "success"}
        assert result_six == {"status": "success"}
        mock_run_one.assert_called_once()
        mock_run_six.assert_called_once()
    finally:
        _disconnect_runner(runner)


def test_on_start_only_filter_runs_only_requested_plugin(tmp_path):
    runner, session = _init_runner_via_on_start(only_plugins=["OWTF-WVS-001"], except_plugins=None, plugin_group="web")
    try:
        assert runner.only_plugins_list == ["OWTF-WVS-001"]
        assert runner.except_plugins_list == []
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_001) is True
            assert runner.chosen_plugin(session, WEB_WVS_006) is False

        allowed_result, allowed_run = _run_process_plugin(runner, session, WEB_WVS_001, tmp_path)
        blocked_result, blocked_run = _run_process_plugin(runner, session, WEB_WVS_006, tmp_path)
        assert allowed_result == {"status": "success"}
        allowed_run.assert_called_once()
        assert blocked_result is None
        blocked_run.assert_not_called()
    finally:
        _disconnect_runner(runner)


def test_on_start_except_filter_with_explicit_group_excludes_blacklisted_plugin(tmp_path):
    runner, session = _init_runner_via_on_start(only_plugins=None, except_plugins=["OWTF-WVS-006"], plugin_group="web")
    try:
        assert runner.only_plugins_list == []
        assert runner.except_plugins_list == ["OWTF-WVS-006"]
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_006) is False
            assert runner.chosen_plugin(session, WEB_WVS_001) is True

        blocked_result, blocked_run = _run_process_plugin(runner, session, WEB_WVS_006, tmp_path)
        allowed_result, allowed_run = _run_process_plugin(runner, session, WEB_WVS_001, tmp_path)
        assert blocked_result is None
        blocked_run.assert_not_called()
        assert allowed_result == {"status": "success"}
        allowed_run.assert_called_once()
    finally:
        _disconnect_runner(runner)


def test_on_start_except_filter_with_plugin_group_none_still_excludes_plugin(tmp_path):
    runner, session = _init_runner_via_on_start(only_plugins=None, except_plugins=["OWTF-WVS-006"], plugin_group=None)
    try:
        assert runner.plugin_group is None
        assert runner.only_plugins_list == []
        assert runner.except_plugins_list == ["OWTF-WVS-006"]
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_006) is False
            assert runner.chosen_plugin(session, WEB_WVS_001) is True
            assert runner.chosen_plugin(session, NET_NET_001) is True

        blocked_result, blocked_run = _run_process_plugin(runner, session, WEB_WVS_006, tmp_path)
        assert blocked_result is None
        blocked_run.assert_not_called()
    finally:
        _disconnect_runner(runner)


def test_on_start_combined_only_and_except_filters():
    runner, session = _init_runner_via_on_start(
        only_plugins=["OWTF-WVS-001", "OWTF-WVS-002"],
        except_plugins=["OWTF-WVS-002"],
        plugin_group="web",
    )
    try:
        assert runner.only_plugins_list == ["OWTF-WVS-001", "OWTF-WVS-002"]
        assert runner.except_plugins_list == ["OWTF-WVS-002"]
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_001) is True
            assert runner.chosen_plugin(session, WEB_WVS_002) is False
            assert runner.chosen_plugin(session, WEB_WVS_006) is False
    finally:
        _disconnect_runner(runner)


def test_on_start_same_plugin_in_only_and_except_prefers_exclusion():
    runner, session = _init_runner_via_on_start(
        only_plugins=["OWTF-WVS-001"],
        except_plugins=["OWTF-WVS-001"],
        plugin_group="web",
    )
    try:
        assert runner.only_plugins_list == ["OWTF-WVS-001"]
        assert runner.except_plugins_list == ["OWTF-WVS-001"]
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_001) is False
    finally:
        _disconnect_runner(runner)


def test_on_start_resolves_plugin_names_and_codes():
    runner, session = _init_runner_via_on_start(
        only_plugins=["Arachni_Unauthenticated", "OWTF-WVS-002"],
        except_plugins=["Skipfish_Unauthenticated"],
        plugin_group="web",
    )
    try:
        assert runner.only_plugins_list == ["OWTF-WVS-001", "OWTF-WVS-002"]
        assert runner.except_plugins_list == ["OWTF-WVS-006"]
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_001) is True
            assert runner.chosen_plugin(session, WEB_WVS_002) is True
            assert runner.chosen_plugin(session, WEB_WVS_006) is False
    finally:
        _disconnect_runner(runner)


def test_on_start_invalid_except_entry_calls_abort_framework():
    with patch("owtf.plugin.runner.abort_framework", side_effect=RuntimeError("aborted")) as mock_abort:
        with pytest.raises(RuntimeError, match="aborted"):
            _init_runner_via_on_start(
                only_plugins=None,
                except_plugins=["OWTF-INVALID-999"],
                plugin_group="web",
            )
    mock_abort.assert_called_once()
    assert "OWTF-INVALID-999" in mock_abort.call_args.args[0]


@pytest.mark.parametrize("plugin_group", ["web", None])
@pytest.mark.parametrize(
    ("only_plugins", "except_plugins"),
    [
        (None, None),
        ([], []),
        ("", ""),
    ],
)
def test_on_start_empty_or_none_filters_leave_lists_empty(only_plugins, except_plugins, plugin_group):
    runner, session = _init_runner_via_on_start(
        only_plugins=only_plugins,
        except_plugins=except_plugins,
        plugin_group=plugin_group,
    )
    try:
        assert runner.only_plugins_list == []
        assert runner.except_plugins_list == []
        with patch("owtf.plugin.runner.get_types_for_plugin_group", return_value=["active"]):
            assert runner.chosen_plugin(session, WEB_WVS_001) is True
            assert runner.chosen_plugin(session, WEB_WVS_006) is True
    finally:
        _disconnect_runner(runner)
