"""
tests.unit.utils.test_timer
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Regression tests for Timer.get_time_as_str. The hour and minute components
have to use floor division so the remaining minutes and seconds survive,
otherwise every reported run time collapses to zero below the hour mark.
"""

from datetime import timedelta

from owtf.utils.timer import Timer


def test_get_time_as_str_keeps_hours_minutes_seconds():
    out = Timer().get_time_as_str(timedelta(hours=1, minutes=1, seconds=1))
    assert out == "1h,  1m,  1s,   0ms", out


def test_get_time_as_str_sub_hour_keeps_minutes_and_seconds():
    out = Timer().get_time_as_str(timedelta(minutes=2, seconds=5))
    assert out == "2m,  5s,   0ms", out
