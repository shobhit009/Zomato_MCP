#!/usr/bin/env python3
"""
zomato-mcp-server (Python)
MCP server for Zomato food ordering — search restaurants, browse menus,
manage a cart, place orders, and track delivery.
"""

from __future__ import annotations

import json
import os
from typing import Optional

from mcp.server.fastmcp import FastMCP

from src.types import DeliveryAddress
from src.zomato_service import (
    add_to_cart,
    clear_cart,
    get_restaurant_menu,
    list_orders,
    place_order,
    remove_from_cart,
    search_restaurants,
    set_delivery_address,
    track_order,
    view_cart,
)

# ─── Server Init ──────────────────────────────────────────────────────────────

mcp = FastMCP("zomato_mcp")


# ─── Helper ───────────────────────────────────────────────────────────────────

def _ok(data: object) -> str:
    return json.dumps(data if isinstance(data, (dict, list)) else
                      data.model_dump() if hasattr(data, "model_dump") else data,
                      indent=2, ensure_ascii=False, default=str)


def _list_ok(items: list) -> str:
    return json.dumps(
        [i.model_dump() if hasattr(i, "model_dump") else i for i in items],
        indent=2, ensure_ascii=False, default=str,
    )


# ─── Tools ───────────────────────────────────────────────────────────────────

@mcp.tool(
    name="zomato_search_restaurants",
    annotations={
        "title": "Search Restaurants",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def zomato_search_restaurants(
    query: Optional[str] = None,
    cuisine: Optional[str] = None,
    veg_only: Optional[bool] = None,
    max_delivery_time: Optional[int] = None,
    min_rating: Optional[float] = None,
) -> str:
    """Search for restaurants available for delivery on Zomato.

    Filters restaurants by name, cuisine type, delivery time, rating,
    and veg-only preference.

    Args:
        query (str, optional): Search term for name, cuisine, or locality
        cuisine (str, optional): Cuisine type (e.g. 'Biryani', 'Pizza')
        veg_only (bool, optional): Only vegetarian restaurants
        max_delivery_time (int, optional): Max delivery time in minutes
        min_rating (float, optional): Minimum rating (1-5)

    Returns:
        JSON array of restaurants with id, name, cuisine, rating,
        delivery_time, delivery_fee, location, offers.

    Examples:
        - "Find biryani restaurants"       → query="biryani"
        - "Fast delivery under 30 mins"    → max_delivery_time=30
        - "Best rated veg restaurants"     → veg_only=True, min_rating=4.5
    """
    try:
        results = search_restaurants(
            query=query,
            cuisine=cuisine,
            veg_only=veg_only,
            max_delivery_time=max_delivery_time,
            min_rating=min_rating,
        )
        return _list_ok(results)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool(
    name="zomato_get_menu",
    annotations={
        "title": "Get Restaurant Menu",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def zomato_get_menu(restaurant_id: str) -> str:
    """Fetch the full menu for a restaurant, grouped by category.

    Args:
        restaurant_id (str): ID from zomato_search_restaurants

    Returns:
        JSON array of menu categories, each with items containing
        id, name, description, price (INR), is_veg, is_available.

    Examples:
        - Get the Meghana Foods menu → restaurant_id="rest_001"
        - Browse Pizza Hut options   → restaurant_id="rest_004"
    """
    try:
        menu = get_restaurant_menu(restaurant_id)
        return _list_ok(menu)
    except ValueError as e:
        return json.dumps({"error": str(e)})


@mcp.tool(
    name="zomato_add_to_cart",
    annotations={
        "title": "Add Item to Cart",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
)
async def zomato_add_to_cart(
    restaurant_id: str,
    item_id: str,
    quantity: int,
    customizations: Optional[dict[str, str]] = None,
) -> str:
    """Add a menu item to the cart. All items must be from the same restaurant.

    Args:
        restaurant_id (str): Restaurant ID
        item_id (str): Menu item ID from zomato_get_menu
        quantity (int): Units to add (1-10)
        customizations (dict, optional): e.g. {"size": "large", "spice": "medium"}

    Returns:
        Updated cart with items, subtotal, delivery_fee, taxes, and total.

    Error cases:
        - "Cart contains items from a different restaurant" → use zomato_clear_cart first
        - "Item not available" → item is currently out of stock
    """
    try:
        cart = add_to_cart(
            restaurant_id=restaurant_id,
            item_id=item_id,
            quantity=quantity,
            customizations=customizations,
        )
        return _ok(cart)
    except ValueError as e:
        return json.dumps({"error": str(e)})


@mcp.tool(
    name="zomato_remove_from_cart",
    annotations={
        "title": "Remove Item from Cart",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },
)
async def zomato_remove_from_cart(item_id: str) -> str:
    """Remove a specific item from the cart entirely (all quantities).

    Args:
        item_id (str): Menu item ID to remove

    Returns:
        Updated cart after removal.
    """
    try:
        cart = remove_from_cart(item_id)
        return _ok(cart)
    except ValueError as e:
        return json.dumps({"error": str(e)})


@mcp.tool(
    name="zomato_view_cart",
    annotations={
        "title": "View Current Cart",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def zomato_view_cart() -> str:
    """View the current cart — items, quantities, and order totals.

    Returns:
        Cart with items array, subtotal, delivery_fee, taxes, total,
        estimated_delivery_time. Returns empty cart if nothing added.
    """
    cart = view_cart()
    return _ok(cart)


@mcp.tool(
    name="zomato_clear_cart",
    annotations={
        "title": "Clear Cart",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def zomato_clear_cart() -> str:
    """Remove all items from the cart and reset it.

    Use when switching restaurants or starting a new order.

    Returns:
        Confirmation message.
    """
    result = clear_cart()
    return json.dumps(result)


@mcp.tool(
    name="zomato_set_delivery_address",
    annotations={
        "title": "Set Delivery Address",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def zomato_set_delivery_address(
    name: str,
    phone: str,
    address_line: str,
    city: str,
    pincode: str,
    landmark: Optional[str] = None,
) -> str:
    """Set or update the delivery address. Must be called before placing an order.

    Args:
        name (str): Recipient's full name (min 2 chars)
        phone (str): 10-digit Indian mobile number (starts with 6-9)
        address_line (str): House/flat number and street
        city (str): City name
        pincode (str): 6-digit postal code
        landmark (str, optional): Nearby landmark

    Returns:
        Saved delivery address.
    """
    try:
        address = set_delivery_address(
            DeliveryAddress(
                name=name,
                phone=phone,
                address_line=address_line,
                landmark=landmark,
                city=city,
                pincode=pincode,
            )
        )
        return _ok(address)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool(
    name="zomato_place_order",
    annotations={
        "title": "Place Order",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
)
async def zomato_place_order(payment_method: str) -> str:
    """Place the order using the current cart and saved delivery address.

    Pre-conditions:
        - Cart must have at least one item (use zomato_add_to_cart)
        - Delivery address must be set (use zomato_set_delivery_address)

    Args:
        payment_method (str): One of: UPI | Card | Cash on Delivery | Zomato Pay

    Returns:
        Order confirmation with order_id, status, estimated_delivery,
        total, and tracking_url.
    """
    try:
        order = place_order(payment_method)
        return _ok(order)
    except ValueError as e:
        return json.dumps({"error": str(e)})


@mcp.tool(
    name="zomato_track_order",
    annotations={
        "title": "Track Order",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
)
async def zomato_track_order(order_id: str) -> str:
    """Get the current status of a placed order.

    Args:
        order_id (str): Order ID in format ZMT######## (from zomato_place_order)

    Returns:
        Order with current status:
            confirmed → preparing → out_for_delivery → delivered
        Also includes estimated_delivery time and tracking_url.
    """
    try:
        order = track_order(order_id)
        return _ok(order)
    except ValueError as e:
        return json.dumps({"error": str(e)})


@mcp.tool(
    name="zomato_list_orders",
    annotations={
        "title": "List Past Orders",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def zomato_list_orders() -> str:
    """List all orders placed in the current session, most recent first.

    Returns:
        Array of orders with order_id, restaurant_name, items,
        total, status, placed_at, and estimated_delivery.
    """
    orders = list_orders()
    return _list_ok(orders)


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    transport = os.getenv("TRANSPORT", "stdio")

    if transport == "http":
        port = int(os.getenv("PORT", "3000"))
        print(f"Starting Zomato MCP server on http://localhost:{port}/mcp", flush=True)
        mcp.settings.port = port
        mcp.settings.host = "0.0.0.0"
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")
