import pytest

from owtf.managers.plugin import get_test_groups_config


def test_blank_lines_and_indented_comments_are_ignored(tmp_path):
    profile = tmp_path / "groups.cfg"
    profile.write_text(
        "\n  # comment\n\t\nCODE-1 | 1 | First group | hint | https://one.example\n"
        "\nCODE-2 | 2 | Second group | hint | https://two.example\n"
    )
    assert [item["code"] for item in get_test_groups_config(profile)] == ["CODE-1", "CODE-2"]


def test_comment_only_profile_is_empty(tmp_path):
    profile = tmp_path / "groups.cfg"
    profile.write_text("\n  # comment\n")
    assert get_test_groups_config(profile) == []


def test_malformed_nonempty_line_still_aborts(tmp_path):
    profile = tmp_path / "groups.cfg"
    profile.write_text("invalid group entry\n")
    with pytest.raises(SystemExit):
        get_test_groups_config(profile)
