"""Unit tests for Order Lookup Tool and PII protection."""

import pytest
from src.tools.order_lookup import OrderLookupTool, normalize_order_id

@pytest.fixture
def order_tool():
    return OrderLookupTool()

def test_normalize_order_id():
    assert normalize_order_id("ORD-1007") == "ORD-1007"
    assert normalize_order_id("ord-1007") == "ORD-1007"
    assert normalize_order_id(" ord-1007 ") == "ORD-1007"
    assert normalize_order_id("ord 1007") == "ORD-1007"
    assert normalize_order_id("ORD1007") == "ORD-1007"
    assert normalize_order_id("Where is ORD-1007 please?") == "ORD-1007"
    assert normalize_order_id("no id here") is None

def test_valid_order_sanitization(order_tool):
    res = order_tool.lookup("ORD-1007")
    assert res["found"] is True
    assert res["status"] == "shipped"
    assert res["carrier"] == "UPS"
    assert res["estimated_delivery"] == "2026-08-22"
    # Verify sensitive fields are strictly excluded
    assert "customer" not in res
    assert "email" not in res
    assert "internal" not in res
    assert "risk_score" not in res

def test_cancelled_order_stale_eta_suppressed(order_tool):
    res = order_tool.lookup("ORD-1004")
    assert res["found"] is True
    assert res["status"] == "cancelled"
    assert res["estimated_delivery"] is None
    assert res["carrier"] is None
    assert "cancelled" in res["customer_safe_message"]

def test_shipped_order_without_eta(order_tool):
    res = order_tool.lookup("ORD-1011")
    assert res["found"] is True
    assert res["status"] == "shipped"
    assert res["carrier"] == "Canada Post"
    assert res["estimated_delivery"] is None

def test_unknown_order(order_tool):
    res = order_tool.lookup("ORD-9999")
    assert res["found"] is False
    assert res["requires_handoff"] is True
