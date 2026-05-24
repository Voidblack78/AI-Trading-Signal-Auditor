import pytest
from signal_auditor.schema import SchemaError, parse_signal, load_signal


def test_parse_minimal_signal():
    s = parse_signal({"id": "x", "asset": "ETH/USDC", "side": "long", "entry": 100})
    assert s.is_long
    assert not s.has_stop


def test_parse_normalizes_side():
    s = parse_signal({"id": "x", "asset": "ETH/USDC", "side": "SHORT", "entry": 100})
    assert s.is_short
    assert not s.is_long


def test_parse_rejects_missing_required():
    with pytest.raises(SchemaError):
        parse_signal({"id": "x", "asset": "ETH/USDC"})


def test_parse_rejects_bad_side():
    with pytest.raises(SchemaError):
        parse_signal({"id": "x", "asset": "ETH/USDC", "side": "buy", "entry": 100})


def test_parse_rejects_non_numeric_entry():
    with pytest.raises(SchemaError):
        parse_signal({"id": "x", "asset": "ETH/USDC", "side": "long", "entry": "abc"})


def test_load_real_seed(seeds_dir):
    s = load_signal(seeds_dir / "clean_eth_long.json")
    assert s.asset == "ETH/USDC"
    assert s.has_stop and s.has_target
    assert s.leverage == 2.0
