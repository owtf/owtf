from datetime import datetime, timedelta

import pytest

from owtf.models.command import Command  # noqa: F401
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput  # noqa: F401
from owtf.models.session import Session  # noqa: F401
from owtf.models.test_group import TestGroup as _TestGroup  # noqa: F401
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401


@pytest.mark.parametrize("start, end", [(None, None), (datetime(2026, 1, 1), None), (None, datetime(2026, 1, 1))])
def test_incomplete_output_has_nullable_runtime_metadata(start, end):
    output = PluginOutput(date_time=datetime(2026, 1, 1), start_time=start, end_time=end, output="")
    assert output.run_time is None
    data = output.to_dict()
    assert data["run_time"] is None
    assert data["start_time"] is None if start is None else data["start_time"] is not None
    assert data["end_time"] is None if end is None else data["end_time"] is not None


def test_plugin_runtime_statistics_ignore_incomplete_recent_outputs():
    start = datetime(2026, 1, 1)
    durations = [100, 200, 5, None, 9, None, None]
    plugin = Plugin(
        outputs=[
            PluginOutput(start_time=start, end_time=start + timedelta(seconds=value) if value is not None else None)
            for value in durations
        ]
    )
    assert plugin.min_time == timedelta(seconds=5)
    assert plugin.max_time == timedelta(seconds=9)


def test_all_incomplete_outputs_have_no_runtime_statistics():
    plugin = Plugin(outputs=[PluginOutput(start_time=None, end_time=None)])
    assert plugin.min_time is None
    assert plugin.max_time is None
