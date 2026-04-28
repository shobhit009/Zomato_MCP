# src/types.py
# ─── Data Models ─────────────────────────────────────────────────────────────

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator


# ─── Restaurant & Menu ────────────────────────────────────────────────────────

class Location(BaseModel):
    address: str
    locality: str
    city: str
    latitude: str
    longitude: str


class CustomizationOption(BaseModel):
    name: str
    extra_cost: float


class Customization(BaseModel):
    name: str
    options: list[CustomizationOption]
    required: bool


class MenuItem(BaseModel):
    id: str
    name: str
    description: str
    price: float
    category: str
    is_veg: bool
    is_available: bool
    customizations: list[Customization] = Field(default_factory=list)


class MenuCategory(BaseModel):
    id: str
    name: str
    items: list[MenuItem]


class Restaurant(BaseModel):
    id: str
    name: str
    cuisine: list[str]
    rating: float
    delivery_time: int          # minutes
    min_order_value: float
    delivery_fee: float
    location: Location
    is_open: bool
    offers: list[str] = Field(default_factory=list)


# ─── Cart & Order ─────────────────────────────────────────────────────────────

class CartItem(BaseModel):
    menu_item_id: str
    restaurant_id: str
    name: str
    quantity: int
    unit_price: float
    customizations: dict[str, str] = Field(default_factory=dict)
    subtotal: float


class Cart(BaseModel):
    restaurant_id: str
    restaurant_name: str
    items: list[CartItem] = Field(default_factory=list)
    subtotal: float = 0.0
    delivery_fee: float = 0.0
    taxes: float = 0.0
    total: float = 0.0
    estimated_delivery_time: int = 0  # minutes


class DeliveryAddress(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=2, description="Recipient's full name")
    phone: str = Field(..., description="10-digit Indian mobile number")
    address_line: str = Field(..., min_length=5, description="House/flat number and street")
    landmark: Optional[str] = Field(default=None, description="Nearby landmark")
    city: str = Field(..., description="City name")
    pincode: str = Field(..., description="6-digit postal pincode")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 10 or v[0] not in "6789":
            raise ValueError("Must be a valid 10-digit Indian mobile number starting with 6-9")
        return v

    @field_validator("pincode")
    @classmethod
    def validate_pincode(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 6:
            raise ValueError("Must be a 6-digit pincode")
        return v


class Order(BaseModel):
    order_id: str
    restaurant_name: str
    items: list[CartItem]
    delivery_address: DeliveryAddress
    payment_method: str
    status: str  # confirmed | preparing | out_for_delivery | delivered | cancelled
    placed_at: str
    estimated_delivery: str
    total: float
    tracking_url: str


# ─── Input Models for MCP Tools ───────────────────────────────────────────────

class SearchRestaurantsInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    query: Optional[str] = Field(default=None, description="Search term for name, cuisine, or locality")
    cuisine: Optional[str] = Field(default=None, description="Cuisine type to filter by (e.g. 'Biryani', 'Pizza')")
    veg_only: Optional[bool] = Field(default=None, description="Only show vegetarian restaurants")
    max_delivery_time: Optional[int] = Field(default=None, ge=1, le=120, description="Max delivery time in minutes")
    min_rating: Optional[float] = Field(default=None, ge=1.0, le=5.0, description="Minimum rating threshold")


class GetMenuInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    restaurant_id: str = Field(..., description="Restaurant ID from zomato_search_restaurants")


class AddToCartInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    restaurant_id: str = Field(..., description="Restaurant ID")
    item_id: str = Field(..., description="Menu item ID from zomato_get_menu")
    quantity: int = Field(..., ge=1, le=10, description="Number of units to add")
    customizations: Optional[dict[str, str]] = Field(default=None, description="Customization key-value pairs")


class RemoveFromCartInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: str = Field(..., description="Menu item ID to remove from cart")


class PlaceOrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_method: str = Field(
        ...,
        description="Payment method: UPI | Card | Cash on Delivery | Zomato Pay"
    )

    @field_validator("payment_method")
    @classmethod
    def validate_payment(cls, v: str) -> str:
        allowed = {"UPI", "Card", "Cash on Delivery", "Zomato Pay"}
        if v not in allowed:
            raise ValueError(f"Must be one of: {', '.join(sorted(allowed))}")
        return v


class TrackOrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(..., description="Order ID in format ZMT########")

    @field_validator("order_id")
    @classmethod
    def validate_order_id(cls, v: str) -> str:
        if not v.startswith("ZMT") or not v[3:].isdigit():
            raise ValueError("Order ID must be in format ZMT followed by digits (e.g. ZMT12345678)")
        return v
