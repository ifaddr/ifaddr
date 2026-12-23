# Copyright (C) 2015 Stefan C. Mueller

import ctypes
import ipaddress
import sys
import unittest
from typing import Any

import pytest

import ifaddr
import ifaddr.netifaces
from ifaddr._shared import ipv6_prefixlength

try:
    import netifaces
except ImportError:
    skip_netifaces = True
else:
    skip_netifaces = False


class TestIfaddr(unittest.TestCase):
    """
    Unittests for :mod:`ifaddr`.

    There isn't much unit-testing that can be done without making assumptions
    on the system or mocking of operating system APIs. So this just contains
    a sanity check for the moment.
    """

    def test_get_adapters_contains_localhost(self) -> None:
        found = False
        adapters = ifaddr.get_adapters()
        for adapter in adapters:
            for ip in adapter.ips:
                if ip.ip == '127.0.0.1':
                    found = True

        self.assertTrue(found, 'No adapter has IP 127.0.0.1: %s' % str(adapters))


@pytest.mark.skipif(skip_netifaces, reason='netifaces not installed')
def test_netifaces_compatibility() -> None:
    interfaces = ifaddr.netifaces.interfaces()
    assert interfaces == netifaces.interfaces()
    # TODO: implement those as well
    # for interface in interfaces:
    #     print(interface)
    #     assert ifaddr.netifaces.ifaddresses(interface) == netifaces.ifaddresses(interface)
    # assert ifaddr.netifaces.gateways() == netifaces.gateways()


def test_ipv6_prefixlength() -> None:
    assert (
        ipv6_prefixlength(ipaddress.IPv6Address('ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff')) == 128
    )
    assert ipv6_prefixlength(ipaddress.IPv6Address('ffff:ffff:ffff:ffff::')) == 64


if sys.platform == 'win32':
    from ifaddr import _win32

    @pytest.mark.parametrize(
        'mac', ['00155d0a0b0c', '020300040506', '020304050600', '020304050607']
    )
    def test_win32_physical_address(monkeypatch: pytest.MonkeyPatch, mac: str) -> None:
        expected = bytes.fromhex(mac)
        adapter = _win32.IP_ADAPTER_ADDRESSES()
        adapter.AdapterName = b'adapter'
        adapter.PhysicalAddressLength = len(expected)
        offset = _win32.IP_ADAPTER_ADDRESSES.PhysicalAddress.offset
        ctypes.memmove(ctypes.addressof(adapter) + offset, expected, len(expected))

        def fake(family: Any, flags: Any, reserved: Any, buffer: Any, size: Any) -> int:
            ctypes.memmove(buffer, ctypes.byref(adapter), ctypes.sizeof(adapter))
            return _win32.NO_ERROR

        monkeypatch.setattr(_win32.iphlpapi, 'GetAdaptersAddresses', fake)
        (result,) = _win32.get_win32_adapters()
        assert result.physical_address == expected
