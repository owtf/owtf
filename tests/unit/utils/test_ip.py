"""
tests.unit.utils.test_ip
~~~~~~~~~~~~~~~~~~~~~~~~
Tests that get_ips_from_hostname() returns every address of a hostname.
"""

import socket
from unittest import mock

import pytest

from owtf.lib.exceptions import UnresolvableTargetException
from owtf.utils.ip import get_ips_from_hostname


def _info(family, address):
    sockaddr = (address, 0) if family == socket.AF_INET else (address, 0, 0, 0)
    return (family, socket.SOCK_STREAM, 6, "", sockaddr)


def test_literal_ip_is_returned_without_a_lookup():
    with mock.patch("owtf.utils.ip.socket.getaddrinfo") as getaddrinfo:
        assert get_ips_from_hostname("192.0.2.1") == ["192.0.2.1"]
        assert get_ips_from_hostname("2001:db8::1") == ["2001:db8::1"]
    getaddrinfo.assert_not_called()


def test_returns_every_address_without_duplicates():
    answer = [
        _info(socket.AF_INET, "192.0.2.1"),
        _info(socket.AF_INET, "192.0.2.2"),
        _info(socket.AF_INET6, "2001:db8::1"),
        _info(socket.AF_INET, "192.0.2.1"),
    ]
    with mock.patch("owtf.utils.ip.socket.getaddrinfo", return_value=answer):
        assert get_ips_from_hostname("example.test") == ["192.0.2.1", "192.0.2.2", "2001:db8::1"]


def test_ipv6_only_host_resolves():
    answer = [_info(socket.AF_INET6, "2001:db8::5")]
    with mock.patch("owtf.utils.ip.socket.getaddrinfo", return_value=answer):
        assert get_ips_from_hostname("v6.example.test") == ["2001:db8::5"]


def test_scope_id_is_dropped():
    answer = [_info(socket.AF_INET6, "fe80::1%eth0")]
    with mock.patch("owtf.utils.ip.socket.getaddrinfo", return_value=answer):
        assert get_ips_from_hostname("local.example.test") == ["fe80::1"]


def test_unresolvable_host_raises():
    with mock.patch("owtf.utils.ip.socket.getaddrinfo", side_effect=socket.gaierror):
        with pytest.raises(UnresolvableTargetException):
            get_ips_from_hostname("nope.example.test")
