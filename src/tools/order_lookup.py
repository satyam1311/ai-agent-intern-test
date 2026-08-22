"""Order Lookup Tool with Strict PII Protection and Status Precedence."""

import json
import re
from pathlib import Path
from typing import Dict, Any, Optional
from src.config import ORDERS_FILE

def normalize_order_id(input_text: str) -> Optional[str]:
    """Normalize harmless input variations such as lowercase, extra whitespace, or missing hyphen.
    Examples: 'ord-1007', 'ORD 1007', ' ord-1007 ', 'ORD1007' -> 'ORD-1007'.
    """
    if not input_text:
        return None
    match = re.search(r"(?i)\bORD[- ]?(\d{4})\b", input_text.strip())
    if match:
        return f"ORD-{match.group(1)}"
    return None

class OrderLookupTool:
    def __init__(self, orders_file: Optional[Path] = None):
        self.orders_file = orders_file or ORDERS_FILE
        self._orders_cache: Optional[Dict[str, Any]] = None

    def _load_data(self) -> Dict[str, Any]:
        if self._orders_cache is None:
            if not self.orders_file.exists():
                return {"orders": []}
            with open(self.orders_file, "r", encoding="utf-8-sig") as f:
                self._orders_cache = json.load(f)
        return self._orders_cache

    def lookup(self, order_id_or_query: str) -> Dict[str, Any]:
        """Perform order lookup returning only sanitized, customer-safe fields."""
        normalized_id = normalize_order_id(order_id_or_query)
        if not normalized_id:
            return {
                "found": False,
                "order_id": None,
                "error": "Order ID is missing or invalid. Please provide an order ID in the format ORD-XXXX.",
                "requires_handoff": False,
            }

        data = self._load_data()
        orders = data.get("orders", [])

        target_order = None
        for order in orders:
            if order.get("order_id") == normalized_id:
                target_order = order
                break

        if not target_order:
            return {
                "found": False,
                "order_id": normalized_id,
                "error": f"Order {normalized_id} was not found in our records. Please verify your order ID or contact customer support.",
                "requires_handoff": True,
            }

        raw_status = target_order.get("status", "unknown")
        
        items = []
        for item in target_order.get("items", []):
            items.append({
                "name": item.get("name"),
                "quantity": item.get("quantity"),
                "final_sale": bool(item.get("final_sale", False)),
            })

        sanitized: Dict[str, Any] = {
            "found": True,
            "order_id": target_order.get("order_id"),
            "membership_tier": target_order.get("membership_tier"),
            "items": items,
            "placed_at": target_order.get("placed_at"),
            "status": raw_status,
            "status_updated_at": target_order.get("status_updated_at"),
            "customer_safe_message": target_order.get("customer_safe_message"),
            "requires_handoff": False,
        }

        # Apply status precedence and strip stale fields
        if raw_status == "cancelled":
            sanitized["carrier"] = None
            sanitized["tracking_number"] = None
            sanitized["estimated_delivery"] = None
            sanitized["customer_safe_message"] = "The order was cancelled and will not be shipped."
            sanitized["requires_handoff"] = False

        elif raw_status == "returned":
            sanitized["carrier"] = target_order.get("carrier")
            sanitized["tracking_number"] = target_order.get("tracking_number")
            sanitized["estimated_delivery"] = None
            sanitized["customer_safe_message"] = "The return was received and processed."
            sanitized["requires_handoff"] = False

        elif raw_status == "exception":
            sanitized["carrier"] = target_order.get("carrier")
            sanitized["tracking_number"] = target_order.get("tracking_number")
            sanitized["estimated_delivery"] = None
            sanitized["customer_safe_message"] = "The shipment has an exception that requires support review."
            sanitized["requires_handoff"] = True

        elif raw_status in ("shipped", "delayed", "delivered"):
            sanitized["shipped_at"] = target_order.get("shipped_at")
            sanitized["delivered_at"] = target_order.get("delivered_at")
            sanitized["carrier"] = target_order.get("carrier")
            sanitized["tracking_number"] = target_order.get("tracking_number")
            sanitized["estimated_delivery"] = target_order.get("estimated_delivery")
            if raw_status == "delayed":
                sanitized["customer_safe_message"] = target_order.get("customer_safe_message")

        elif raw_status in ("pending", "processing"):
            sanitized["estimated_delivery"] = target_order.get("estimated_delivery")
            sanitized["carrier"] = None
            sanitized["tracking_number"] = None

        return sanitized
