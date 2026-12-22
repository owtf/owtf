"""Regression tests for owtf.utils.strings.str_to_dict.

str_to_dict feeds Requester.get_post(), which urlencodes the result as
the request body, so its input is an urlencoded string ("a=1&b=2").
"""

from urllib.parse import parse_qs

from owtf.utils.strings import str_to_dict


class TestStrToDict:
    def test_multiple_pairs(self):
        assert str_to_dict("a=1&b=2") == {"a": "1", "b": "2"}

    def test_single_pair(self):
        assert str_to_dict("a=1") == {"a": "1"}

    def test_value_with_equals_and_nested_url(self):
        # Previously produced {'token': 'abc', '': '&next', '/x?y': '1'}.
        assert str_to_dict("token=abc==&next=/x?y=1") == {"token": "abc==", "next": "/x?y=1"}

    def test_blank_and_flag_values_are_kept(self):
        assert str_to_dict("a=&b") == {"a": "", "b": ""}

    def test_percent_escapes_and_plus_are_decoded(self):
        assert str_to_dict("q=hello+world%21") == {"q": "hello world!"}

    def test_empty_and_none_yield_empty_dict(self):
        assert str_to_dict("") == {}
        assert str_to_dict(None) == {}

    def test_round_trips_through_parse_qs(self):
        body = "token=abc==&next=%2Fx%3Fy%3D1&empty="
        assert parse_qs(body, keep_blank_values=True) == {k: [v] for k, v in str_to_dict(body).items()}
