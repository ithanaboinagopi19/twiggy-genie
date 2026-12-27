
import os
import httpx
from mcp.server.fastmcp import FastMCP


# FastAPI backend runs on port 8000.
# MCP server runs separately on port 8001.
API_BASE_URL = os.getenv(
    "TWIGGY_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


mcp = FastMCP(
    "Twiggy Genie Food Ordering",
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8001"))
)


def call_api(method: str, path: str, **kwargs):
    """Send a request to the existing FastAPI backend."""
    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.request(
                method,
                f"{API_BASE_URL}{path}",
                **kwargs
            )

        if response.is_error:
            try:
                detail = response.json().get(
                    "detail",
                    response.text
                )
            except Exception:
                detail = response.text

            return {
                "success": False,
                "status_code": response.status_code,
                "error": detail
            }

        return response.json()

    except httpx.RequestError as error:
        return {
            "success": False,
            "error": f"Backend connection failed: {str(error)}"
        }


# ---------------- RESTAURANT SEARCH ----------------

@mcp.tool()
def search_restaurants(
    city: str = "",
    cuisine: str = "",
    min_rating: float | None = None,
    open_only: bool = True,
    limit: int = 10
) -> dict:
    """
    Search restaurants by city, cuisine or dietary preference.

    Supports:
    - Vegetarian food
    - Jain food
    - Non-vegetarian food
    - Regular cuisine categories
    - Minimum restaurant rating
    - Open restaurant filtering
    """

    params = {
        "open_only": open_only,
        "limit": limit
    }

    if city:
        params["city"] = city

    if cuisine:
        params["cuisine"] = cuisine

    if min_rating is not None:
        params["min_rating"] = min_rating

    return call_api(
        "GET",
        "/restaurants/search",
        params=params
    )


# ---------------- MENU ----------------

@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """Get all available dishes and prices for a restaurant."""
    return call_api(
        "GET",
        f"/restaurants/{restaurant_id}/menu"
    )


# ---------------- CART ----------------

@mcp.tool()
def add_to_cart(
    user_id: int,
    dish_id: str,
    quantity: int = 1
) -> dict:
    """Add a dish to the user's active cart."""
    return call_api(
        "POST",
        "/cart/add",
        json={
            "user_id": user_id,
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


@mcp.tool()
def view_cart(user_id: int) -> dict:
    """View the user's current cart and total amount."""
    return call_api(
        "GET",
        f"/cart/{user_id}"
    )


# ---------------- ORDER PREVIEW ----------------

@mcp.tool()
def preview_order(user_id: int) -> dict:
    """
    Generate an order preview.

    Show the restaurant, items, total and delivery address to the user.
    The user must explicitly approve before place_order is called.
    """
    return call_api(
        "POST",
        "/orders/preview",
        json={"user_id": user_id}
    )


# ---------------- ORDER PLACEMENT ----------------

@mcp.tool()
def place_order(
    user_id: int,
    confirmation_id: str
) -> dict:
    """
    Place an order using a valid preview confirmation ID.

    Only call this tool after the user explicitly confirms the preview.
    Never assume consent from browsing, adding items or requesting a preview.
    """
    return call_api(
        "POST",
        "/orders/place",
        json={
            "user_id": user_id,
            "confirmation_id": confirmation_id
        }
    )


# ---------------- ORDER TRACKING ----------------

@mcp.tool()
def track_order(
    order_id: int,
    user_id: int
) -> dict:
    """Track an existing order belonging to the specified user."""
    return call_api(
        "GET",
        f"/orders/{order_id}",
        params={"user_id": user_id}
    )


# ---------------- ORDER CANCELLATION ----------------

@mcp.tool()
def cancel_order(
    order_id: int,
    user_id: int
) -> dict:
    """Request cancellation of the specified user's order."""
    return call_api(
        "POST",
        f"/orders/{order_id}/cancel",
        json={"user_id": user_id}
    )


# ---------------- START MCP SERVER ----------------

if __name__ == "__main__":
    print("Starting Twiggy Genie MCP server...")
    print(f"MCP server running on port {os.getenv('PORT', '8001')}")

    mcp.run(transport="streamable-http")
