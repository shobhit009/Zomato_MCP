# src/zomato_service.py
# Business logic, mock data, and in-memory session state

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Optional

from src.constants import TAX_RATE
from src.types import (
    Cart, CartItem, DeliveryAddress, Location,
    MenuCategory, MenuItem, Order, Restaurant,
)

# ─── Mock Restaurant Data ─────────────────────────────────────────────────────
# Zomato's public consumer API was deprecated in 2020.
# Replace these with live API calls if you have a Zomato partner key.

MOCK_RESTAURANTS: list[Restaurant] = [
    Restaurant(
        id="rest_001",
        name="Meghana Foods",
        cuisine=["Biryani", "Andhra", "North Indian"],
        rating=4.5,
        delivery_time=35,
        min_order_value=200,
        delivery_fee=30,
        location=Location(address="11/1, Residency Road", locality="Richmond Town",
                          city="Bangalore", latitude="12.9716", longitude="77.5946"),
        is_open=True,
        offers=["20% off on orders above ₹399"],
    ),
    Restaurant(
        id="rest_002",
        name="Truffles",
        cuisine=["American", "Burgers", "Continental"],
        rating=4.6,
        delivery_time=40,
        min_order_value=300,
        delivery_fee=50,
        location=Location(address="23, St Marks Road", locality="St Marks Road",
                          city="Bangalore", latitude="12.9711", longitude="77.5969"),
        is_open=True,
        offers=["Free delivery on first order"],
    ),
    Restaurant(
        id="rest_003",
        name="Vidyarthi Bhavan",
        cuisine=["South Indian", "Breakfast"],
        rating=4.3,
        delivery_time=25,
        min_order_value=150,
        delivery_fee=20,
        location=Location(address="32, Gandhi Bazaar Main Road", locality="Basavanagudi",
                          city="Bangalore", latitude="12.9413", longitude="77.5729"),
        is_open=True,
    ),
    Restaurant(
        id="rest_004",
        name="Pizza Hut",
        cuisine=["Pizza", "Italian", "Fast Food"],
        rating=4.1,
        delivery_time=30,
        min_order_value=250,
        delivery_fee=40,
        location=Location(address="MG Road", locality="MG Road",
                          city="Bangalore", latitude="12.9758", longitude="77.6072"),
        is_open=True,
        offers=["Buy 1 Get 1 on medium pizzas"],
    ),
]

MOCK_MENUS: dict[str, list[MenuCategory]] = {
    "rest_001": [
        MenuCategory(id="cat_001", name="Biryani", items=[
            MenuItem(id="item_001", name="Chicken Biryani (Full)", description="Aromatic basmati rice with tender chicken", price=380, category="Biryani", is_veg=False, is_available=True),
            MenuItem(id="item_002", name="Chicken Biryani (Half)", description="Aromatic basmati rice with tender chicken", price=220, category="Biryani", is_veg=False, is_available=True),
            MenuItem(id="item_003", name="Veg Biryani", description="Fragrant rice with mixed vegetables", price=280, category="Biryani", is_veg=True, is_available=True),
            MenuItem(id="item_004", name="Mutton Biryani (Full)", description="Rich biryani with tender mutton", price=460, category="Biryani", is_veg=False, is_available=True),
        ]),
        MenuCategory(id="cat_002", name="Curries", items=[
            MenuItem(id="item_005", name="Chicken Curry", description="Classic Andhra-style chicken curry", price=280, category="Curries", is_veg=False, is_available=True),
            MenuItem(id="item_006", name="Paneer Butter Masala", description="Creamy tomato-based paneer curry", price=260, category="Curries", is_veg=True, is_available=True),
        ]),
    ],
    "rest_002": [
        MenuCategory(id="cat_003", name="Burgers", items=[
            MenuItem(id="item_007", name="Classic Cheeseburger", description="Juicy beef patty with cheddar cheese", price=320, category="Burgers", is_veg=False, is_available=True),
            MenuItem(id="item_008", name="Mushroom Swiss Burger", description="Sauteed mushrooms with Swiss cheese", price=350, category="Burgers", is_veg=True, is_available=True),
            MenuItem(id="item_009", name="BBQ Bacon Burger", description="Smoky BBQ sauce with crispy bacon", price=390, category="Burgers", is_veg=False, is_available=True),
        ]),
        MenuCategory(id="cat_004", name="Sides & Drinks", items=[
            MenuItem(id="item_010", name="Truffle Fries", description="Crispy fries tossed in truffle oil", price=180, category="Sides", is_veg=True, is_available=True),
            MenuItem(id="item_011", name="Chocolate Shake", description="Thick creamy chocolate milkshake", price=200, category="Drinks", is_veg=True, is_available=True),
        ]),
    ],
    "rest_003": [
        MenuCategory(id="cat_005", name="Breakfast", items=[
            MenuItem(id="item_012", name="Masala Dosa", description="Crispy dosa with spiced potato filling", price=80, category="Breakfast", is_veg=True, is_available=True),
            MenuItem(id="item_013", name="Plain Dosa", description="Classic crispy rice crepe", price=50, category="Breakfast", is_veg=True, is_available=True),
            MenuItem(id="item_014", name="Idli (2 pcs)", description="Steamed rice cakes with sambar and chutney", price=40, category="Breakfast", is_veg=True, is_available=True),
            MenuItem(id="item_015", name="Vada (2 pcs)", description="Crispy lentil fritters", price=50, category="Breakfast", is_veg=True, is_available=True),
        ]),
    ],
    "rest_004": [
        MenuCategory(id="cat_006", name="Pizzas", items=[
            MenuItem(id="item_016", name="Margherita (Medium)", description="Classic tomato sauce and mozzarella", price=299, category="Pizzas", is_veg=True, is_available=True),
            MenuItem(id="item_017", name="Pepperoni (Medium)", description="Loaded with pepperoni slices", price=399, category="Pizzas", is_veg=False, is_available=True),
            MenuItem(id="item_018", name="BBQ Chicken (Large)", description="Smoky BBQ chicken with bell peppers", price=549, category="Pizzas", is_veg=False, is_available=True),
            MenuItem(id="item_019", name="Veggie Supreme (Medium)", description="Loaded with fresh vegetables", price=349, category="Pizzas", is_veg=True, is_available=True),
        ]),
        MenuCategory(id="cat_007", name="Sides", items=[
            MenuItem(id="item_020", name="Garlic Bread (6 pcs)", description="Toasted garlic bread with herb butter", price=149, category="Sides", is_veg=True, is_available=True),
        ]),
    ],
}

# ─── In-Memory Session State ──────────────────────────────────────────────────

class SessionState:
    def __init__(self) -> None:
        self.cart: Optional[Cart] = None
        self.orders: list[Order] = []
        self.delivery_address: Optional[DeliveryAddress] = None

session = SessionState()

# ─── Helper Functions ─────────────────────────────────────────────────────────

def _recalc_cart(cart: Cart) -> Cart:
    subtotal = sum(item.subtotal for item in cart.items)
    restaurant = next((r for r in MOCK_RESTAURANTS if r.id == cart.restaurant_id), None)
    delivery_fee = restaurant.delivery_fee if restaurant else 0.0
    taxes = round(subtotal * TAX_RATE, 2)
    return cart.model_copy(update={
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "taxes": taxes,
        "total": subtotal + delivery_fee + taxes,
    })


def _find_menu_item(restaurant_id: str, item_id: str) -> Optional[MenuItem]:
    menu = MOCK_MENUS.get(restaurant_id, [])
    for category in menu:
        for item in category.items:
            if item.id == item_id:
                return item
    return None


def _generate_order_id() -> str:
    return f"ZMT{int(time.time() * 1000) % 100_000_000:08d}"


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _add_minutes(minutes: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()


def _empty_cart() -> Cart:
    return Cart(restaurant_id="", restaurant_name="")


# ─── Service Functions ────────────────────────────────────────────────────────

def search_restaurants(
    query: Optional[str] = None,
    cuisine: Optional[str] = None,
    veg_only: Optional[bool] = None,
    max_delivery_time: Optional[int] = None,
    min_rating: Optional[float] = None,
) -> list[Restaurant]:
    results = [r for r in MOCK_RESTAURANTS if r.is_open]

    if query:
        q = query.lower()
        results = [
            r for r in results
            if q in r.name.lower()
            or any(q in c.lower() for c in r.cuisine)
            or q in r.location.locality.lower()
        ]
    if cuisine:
        c = cuisine.lower()
        results = [r for r in results if any(c in x.lower() for x in r.cuisine)]
    if max_delivery_time is not None:
        results = [r for r in results if r.delivery_time <= max_delivery_time]
    if min_rating is not None:
        results = [r for r in results if r.rating >= min_rating]

    return results


def get_restaurant_menu(restaurant_id: str) -> list[MenuCategory]:
    menu = MOCK_MENUS.get(restaurant_id)
    if menu is None:
        raise ValueError(
            f"Restaurant '{restaurant_id}' not found. "
            "Use zomato_search_restaurants to find valid restaurant IDs."
        )
    return menu


def add_to_cart(
    restaurant_id: str,
    item_id: str,
    quantity: int,
    customizations: Optional[dict[str, str]] = None,
) -> Cart:
    restaurant = next((r for r in MOCK_RESTAURANTS if r.id == restaurant_id), None)
    if not restaurant:
        raise ValueError(
            f"Restaurant '{restaurant_id}' not found. "
            "Use zomato_search_restaurants to find valid restaurant IDs."
        )

    if session.cart and session.cart.restaurant_id != restaurant_id:
        raise ValueError(
            "Cart already contains items from a different restaurant. "
            "Use zomato_clear_cart to start fresh, then add items from the new restaurant."
        )

    item = _find_menu_item(restaurant_id, item_id)
    if not item:
        raise ValueError(
            f"Item '{item_id}' not found in this restaurant's menu. "
            "Use zomato_get_menu to browse available items."
        )
    if not item.is_available:
        raise ValueError(f"'{item.name}' is currently unavailable.")

    if session.cart is None:
        session.cart = Cart(
            restaurant_id=restaurant_id,
            restaurant_name=restaurant.name,
            delivery_fee=restaurant.delivery_fee,
            estimated_delivery_time=restaurant.delivery_time,
        )

    # Update quantity if item already in cart, else append
    existing = next((i for i in session.cart.items if i.menu_item_id == item_id), None)
    if existing:
        idx = session.cart.items.index(existing)
        updated = existing.model_copy(update={
            "quantity": existing.quantity + quantity,
            "subtotal": (existing.quantity + quantity) * existing.unit_price,
        })
        session.cart.items[idx] = updated
    else:
        session.cart.items.append(CartItem(
            menu_item_id=item_id,
            restaurant_id=restaurant_id,
            name=item.name,
            quantity=quantity,
            unit_price=item.price,
            customizations=customizations or {},
            subtotal=item.price * quantity,
        ))

    session.cart = _recalc_cart(session.cart)
    return session.cart


def remove_from_cart(item_id: str) -> Cart:
    if not session.cart:
        raise ValueError("Cart is empty. Add items using zomato_add_to_cart.")

    idx = next((i for i, x in enumerate(session.cart.items) if x.menu_item_id == item_id), None)
    if idx is None:
        raise ValueError(f"Item '{item_id}' is not in your cart.")

    session.cart.items.pop(idx)

    if not session.cart.items:
        session.cart = None
        return _empty_cart()

    session.cart = _recalc_cart(session.cart)
    return session.cart


def view_cart() -> Cart:
    return session.cart or _empty_cart()


def clear_cart() -> dict[str, str]:
    session.cart = None
    return {"message": "Cart cleared successfully."}


def set_delivery_address(address: DeliveryAddress) -> DeliveryAddress:
    session.delivery_address = address
    return session.delivery_address


def place_order(payment_method: str) -> Order:
    if not session.cart or not session.cart.items:
        raise ValueError(
            "Cart is empty. Add items using zomato_add_to_cart before placing an order."
        )
    if not session.delivery_address:
        raise ValueError(
            "No delivery address set. Use zomato_set_delivery_address to add your address."
        )

    restaurant = next((r for r in MOCK_RESTAURANTS if r.id == session.cart.restaurant_id), None)
    if not restaurant or not restaurant.is_open:
        raise ValueError("Restaurant is currently closed.")

    order = Order(
        order_id=_generate_order_id(),
        restaurant_name=session.cart.restaurant_name,
        items=list(session.cart.items),
        delivery_address=session.delivery_address,
        payment_method=payment_method,
        status="confirmed",
        placed_at=_iso_now(),
        estimated_delivery=_add_minutes(session.cart.estimated_delivery_time),
        total=session.cart.total,
        tracking_url=f"https://www.zomato.com/track/order/{_generate_order_id()}",
    )

    session.orders.append(order)
    session.cart = None
    return order


def track_order(order_id: str) -> Order:
    order = next((o for o in session.orders if o.order_id == order_id), None)
    if not order:
        raise ValueError(
            f"Order '{order_id}' not found. "
            "Use zomato_list_orders to see your recent orders."
        )

    # Simulate status progression based on elapsed time
    placed = datetime.fromisoformat(order.placed_at)
    elapsed_mins = (datetime.now(timezone.utc) - placed).total_seconds() / 60

    if elapsed_mins < 5:
        status = "confirmed"
    elif elapsed_mins < 20:
        status = "preparing"
    elif elapsed_mins < 35:
        status = "out_for_delivery"
    else:
        status = "delivered"

    idx = session.orders.index(order)
    session.orders[idx] = order.model_copy(update={"status": status})
    return session.orders[idx]


def list_orders() -> list[Order]:
    return list(reversed(session.orders))
