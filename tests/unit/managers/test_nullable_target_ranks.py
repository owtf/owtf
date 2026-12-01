import pytest

from owtf.models.command import Command  # noqa: F401
from owtf.models.grep_output import GrepOutput  # noqa: F401
from owtf.models.plugin import Plugin  # noqa: F401
from owtf.models.plugin_output import PluginOutput  # noqa: F401
from owtf.models.session import Session  # noqa: F401
from owtf.models.target import Target
from owtf.models.test_group import TestGroup as _TestGroup  # noqa: F401
from owtf.models.url import Url  # noqa: F401
from owtf.models.work import Work  # noqa: F401


@pytest.mark.parametrize("field", ["user_rank", "owtf_rank"])
@pytest.mark.parametrize("values, expected", [([None, 0, 2], 2), ([None, 0], 0), ([None], -1), ([], -1)])
def test_null_ranks_do_not_break_target_summary(field, values, expected):
    target = Target(poutputs=[PluginOutput(**{field: value}) for value in values])
    assert getattr(target, "max_" + field) == expected
