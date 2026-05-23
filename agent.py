"""spaCy intent classifier + entity extraction + intent-action dispatcher."""

import json
import re

import spacy

from context import get_context, update_context
from database import (
    add_to_cart,
    clear_cart,
    get_cart,
    get_cart_count,
    get_product,
    remove_from_cart,
    search_products,
)

# ---------------------------------------------------------------------------
# Model (loaded once at import time)
# ---------------------------------------------------------------------------

nlp = spacy.load("spacy_data/output/model-best")

# ---------------------------------------------------------------------------
# Entity extraction tables
# ---------------------------------------------------------------------------

CATEGORY_KEYWORDS: dict[str, str] = {
    "sneaker": "Footwear",
    "sneakers": "Footwear",
    "shoe": "Footwear",
    "shoes": "Footwear",
    "boot": "Footwear",
    "boots": "Footwear",
    "ankle boot": "Footwear",
    "sandal": "Footwear",
    "sandals": "Footwear",
    "flip flop": "Footwear",
    "flip flops": "Footwear",
    "footwear": "Footwear",
    "jacket": "Outerwear",
    "jackets": "Outerwear",
    "coat": "Outerwear",
    "coats": "Outerwear",
    "outerwear": "Outerwear",
    "puffer": "Outerwear",
    "trench": "Outerwear",
    "rain jacket": "Outerwear",
    "biker": "Outerwear",
    "shirt": "Tops",
    "shirts": "Tops",
    "tee": "Tops",
    "tees": "Tops",
    "t-shirt": "Tops",
    "t shirt": "Tops",
    "hoodie": "Tops",
    "hoodies": "Tops",
    "polo": "Tops",
    "top": "Tops",
    "tops": "Tops",
    "oxford": "Tops",
    "jeans": "Bottoms",
    "pants": "Bottoms",
    "trousers": "Bottoms",
    "bottoms": "Bottoms",
    "cargo": "Bottoms",
    "dress": "Dresses",
    "dresses": "Dresses",
    "gown": "Dresses",
    "gowns": "Dresses",
    "mini dress": "Dresses",
    "bag": "Accessories",
    "bags": "Accessories",
    "backpack": "Accessories",
    "backpacks": "Accessories",
    "accessories": "Accessories",
    "tote": "Accessories",
}

COLORS = [
    "red", "blue", "black", "white", "green", "yellow", "pink",
    "brown", "grey", "gray", "navy", "beige", "purple", "orange",
    "silver", "gold", "olive", "tan", "floral", "khaki",
]

ORDINAL_MAP: dict[str, int] = {
    "first": 0, "1st": 0,
    "second": 1, "2nd": 1,
    "third": 2, "3rd": 2,
    "fourth": 3, "4th": 3,
    "fifth": 4, "5th": 4,
    "1": 0, "2": 1, "3": 2, "4": 3, "5": 4,
}

STOPWORDS = {
    "show", "me", "find", "search", "look", "for", "i", "want", "need",
    "get", "give", "do", "you", "have", "any", "the", "a", "an", "some",
    "items", "products", "please", "can", "could", "would", "like", "to",
    "buy", "purchase", "add", "remove", "delete", "from", "my", "cart",
    "basket", "see", "view", "check", "open", "display", "list", "show",
    "all", "new", "this", "that", "it", "one", "is", "are", "what",
    "which", "tell", "about", "more", "details", "also", "just", "only",
}


# ---------------------------------------------------------------------------
# Intent classification
# ---------------------------------------------------------------------------

def classify_intent(text: str) -> tuple[str, float]:
    doc = nlp(text)
    top_label = max(doc.cats, key=doc.cats.get)
    return top_label, doc.cats[top_label]


# ---------------------------------------------------------------------------
# Entity helpers
# ---------------------------------------------------------------------------

def extract_price_filter(text: str):
    """Return (kind, val1, val2) or None."""
    t = text.lower()
    m = re.search(r"between\s+(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?)", t)
    if m:
        return ("between", float(m.group(1)), float(m.group(2)))
    m = re.search(
        r"(?:under|below|less than|cheaper than|max|at most|no more than)\s+(\d+(?:\.\d+)?)", t
    )
    if m:
        return ("under", float(m.group(1)), None)
    m = re.search(
        r"(?:above|over|more than|at least|minimum|premium above|above)\s+(\d+(?:\.\d+)?)", t
    )
    if m:
        return ("above", float(m.group(1)), None)
    return None


def extract_ordinal(text: str) -> int | None:
    t = text.lower()
    for word, idx in ORDINAL_MAP.items():
        if re.search(r"\b" + re.escape(word) + r"\b", t):
            return idx
    return None


def extract_category(text: str) -> str | None:
    t = text.lower()
    # Check multi-word keywords first (longer matches take priority)
    for keyword in sorted(CATEGORY_KEYWORDS, key=len, reverse=True):
        if keyword in t:
            return CATEGORY_KEYWORDS[keyword]
    return None


def extract_colors(text: str) -> list[str]:
    t = text.lower()
    return [c for c in COLORS if re.search(r"\b" + c + r"\b", t)]


def extract_search_terms(text: str) -> list[str]:
    words = re.findall(r"\b\w+\b", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 2]


# ---------------------------------------------------------------------------
# Product resolution helpers
# ---------------------------------------------------------------------------

def resolve_product_from_list(ordinal, results_list, focused_product) -> int | None:
    if ordinal is not None and results_list and ordinal < len(results_list):
        return results_list[ordinal]
    if focused_product:
        return focused_product
    return None


def format_product_list(products: list[dict]) -> tuple[str, list[int]]:
    if not products:
        return "", []
    lines = []
    ids = []
    for i, p in enumerate(products, 1):
        lines.append(f"{i}. **{p['name']}** — €{p['price']:.2f} ({p['category']})")
        ids.append(p["id"])
    return "\n".join(lines), ids


# ---------------------------------------------------------------------------
# Intent handlers
# ---------------------------------------------------------------------------

def handle_greet(session_id, text, ctx):
    return {
        "reply": (
            "Welcome to the shop! I can help you:\n"
            "- Search for products (\"show me sneakers\")\n"
            "- Filter by price (\"under €50\")\n"
            "- Manage your cart (\"add the first one\", \"show my cart\")\n"
            "- Checkout (\"proceed to checkout\")\n\n"
            "What are you looking for today?"
        ),
        "products": [],
    }


def handle_search_product(session_id, text, ctx):
    category = extract_category(text)
    colors = extract_colors(text)
    terms = extract_search_terms(text) if not category else []

    products = search_products(terms=terms or None, category=category, colors=colors or None)

    # Broaden if empty
    if not products and category:
        products = search_products(category=category)
    if not products and terms:
        products = search_products(terms=terms[:1])

    if not products:
        update_context(session_id, last_search_results=[], last_intent="search_product")
        return {
            "reply": "I couldn't find products matching that. Try searching for sneakers, jackets, dresses, bags, etc.",
            "products": [],
        }

    text_list, ids = format_product_list(products)
    update_context(
        session_id,
        last_search_results=ids,
        focused_product=ids[0] if len(ids) == 1 else None,
        last_intent="search_product",
    )
    count = len(products)
    return {
        "reply": (
            f"Found {count} item{'s' if count != 1 else ''}:\n\n{text_list}\n\n"
            "Say \"add the first one\", \"tell me more about the second\", or filter by price."
        ),
        "products": products,
    }


def handle_filter_by_price(session_id, text, ctx):
    pf = extract_price_filter(text)
    if not pf:
        return {
            "reply": "I didn't catch a price range. Try: \"under 50\", \"between 50 and 100\", or \"above 200\".",
            "products": [],
        }

    kind, val1, val2 = pf
    source_ids = ctx.get("last_search_results") or None

    if kind == "under":
        products = search_products(product_ids=source_ids, max_price=val1)
        desc = f"under €{val1:.0f}"
    elif kind == "above":
        products = search_products(product_ids=source_ids, min_price=val1)
        desc = f"above €{val1:.0f}"
    else:
        products = search_products(product_ids=source_ids, min_price=val1, max_price=val2)
        desc = f"between €{val1:.0f} and €{val2:.0f}"

    if not products:
        return {
            "reply": f"No products found {desc}. Try a different price range.",
            "products": [],
        }

    text_list, ids = format_product_list(products)
    update_context(
        session_id,
        last_search_results=ids,
        focused_product=ids[0] if len(ids) == 1 else None,
        last_intent="filter_by_price",
    )
    return {
        "reply": f"Products {desc} ({len(products)} found):\n\n{text_list}",
        "products": products,
    }


def handle_ask_product_details(session_id, text, ctx):
    ordinal = extract_ordinal(text)
    product_id = resolve_product_from_list(
        ordinal, ctx.get("last_search_results", []), ctx.get("focused_product")
    )

    if not product_id:
        return {
            "reply": "Which product would you like details on? Search first, then say \"tell me about the first one\".",
            "products": [],
        }

    product = get_product(product_id)
    if not product:
        return {"reply": "I couldn't find that product.", "products": []}

    update_context(session_id, focused_product=product_id, last_intent="ask_product_details")

    sizes = json.loads(product["sizes"]) if product["sizes"] else []
    colors = json.loads(product["colors"]) if product["colors"] else []

    lines = [
        f"**{product['name']}**",
        f"Price: €{product['price']:.2f}",
        f"Category: {product['category']}",
        f"{product['description']}",
    ]
    if product["material"]:
        lines.append(f"Material: {product['material']}")
    if sizes:
        lines.append(f"Sizes: {', '.join(sizes)}")
    if colors:
        lines.append(f"Colors: {', '.join(colors)}")
    lines.append(f"In Stock: {'Yes' if product['in_stock'] else 'No'}")

    return {"reply": "\n".join(lines), "products": [product]}


def handle_add_to_cart(session_id, text, ctx):
    ordinal = extract_ordinal(text)
    product_id = resolve_product_from_list(
        ordinal, ctx.get("last_search_results", []), ctx.get("focused_product")
    )

    # Fallback: keyword search in the message
    if not product_id:
        terms = extract_search_terms(text)
        category = extract_category(text)
        if terms or category:
            results = search_products(
                terms=terms or None,
                category=category,
            )
            if results:
                product_id = results[0]["id"]

    if not product_id:
        return {
            "reply": "I'm not sure which product to add. Search first, then say \"add the first one\".",
            "products": [],
        }

    product = get_product(product_id)
    if not product:
        return {"reply": "I couldn't find that product.", "products": []}

    add_to_cart(session_id, product_id)
    update_context(session_id, focused_product=product_id, last_intent="add_to_cart")

    return {
        "reply": f"**{product['name']}** has been added to your cart! Continue shopping or say \"checkout\" when ready.",
        "products": [],
    }


def handle_remove_from_cart(session_id, text, ctx):
    ordinal = extract_ordinal(text)
    cart_listed = ctx.get("cart_items_listed", [])
    focused = ctx.get("focused_product")

    product_id = None

    # 1. Ordinal into cart_items_listed
    if ordinal is not None and cart_listed and ordinal < len(cart_listed):
        product_id = cart_listed[ordinal]

    # 2. Focused product (if it's in the cart)
    if not product_id and focused:
        cart = get_cart(session_id)
        cart_ids = [item["product_id"] for item in cart["items"]]
        if focused in cart_ids:
            product_id = focused

    # 3. Keyword match against cart item names
    if not product_id:
        terms = extract_search_terms(text)
        if terms:
            cart = get_cart(session_id)
            for item in cart["items"]:
                if any(t in item["name"].lower() for t in terms):
                    product_id = item["product_id"]
                    break

    if not product_id:
        return {
            "reply": "Not sure which item to remove. Say \"show my cart\" first, then \"remove the first one\".",
            "products": [],
        }

    product = get_product(product_id)
    remove_from_cart(session_id, product_id)
    update_context(session_id, focused_product=None, last_intent="remove_from_cart")

    name = product["name"] if product else "Item"
    return {"reply": f"**{name}** has been removed from your cart.", "products": []}


def handle_view_cart(session_id, text, ctx):
    cart = get_cart(session_id)
    if not cart["items"]:
        return {
            "reply": "Your cart is empty. Browse products and add some items!",
            "products": [],
        }

    lines = []
    ids = []
    for i, item in enumerate(cart["items"], 1):
        lines.append(f"{i}. **{item['name']}** × {item['quantity']} — €{item['subtotal']:.2f}")
        ids.append(item["product_id"])

    lines.append(f"\n**Total: €{cart['total']:.2f}**")
    update_context(session_id, cart_items_listed=ids, last_intent="view_cart")

    return {
        "reply": (
            "Your cart:\n\n" + "\n".join(lines) +
            "\n\nSay \"checkout\" to place your order or \"remove the first one\" to remove an item."
        ),
        "products": [],
    }


def handle_checkout(session_id, text, ctx):
    cart = get_cart(session_id)
    if not cart["items"]:
        return {
            "reply": "Your cart is empty! Add some items first before checking out.",
            "products": [],
        }

    lines = [f"• {item['name']} × {item['quantity']} — €{item['subtotal']:.2f}" for item in cart["items"]]
    total = cart["total"]

    clear_cart(session_id)
    update_context(
        session_id,
        last_search_results=[],
        focused_product=None,
        cart_items_listed=[],
        last_intent="checkout",
    )

    return {
        "reply": (
            "Order placed successfully!\n\n" +
            "\n".join(lines) +
            f"\n\n**Total: €{total:.2f}**\n\n"
            "Thank you for shopping with us! Your items will arrive in 3–5 business days."
        ),
        "products": [],
    }


def handle_fallback(session_id, text, ctx):
    return {
        "reply": (
            "I'm a shopping assistant — I can help you browse products, manage your cart, and checkout. "
            "Try \"show me jackets\" or \"what's in my cart\"?"
        ),
        "products": [],
    }


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

HANDLERS = {
    "greet": handle_greet,
    "search_product": handle_search_product,
    "filter_by_price": handle_filter_by_price,
    "ask_product_details": handle_ask_product_details,
    "add_to_cart": handle_add_to_cart,
    "remove_from_cart": handle_remove_from_cart,
    "view_cart": handle_view_cart,
    "checkout": handle_checkout,
    "fallback_out_of_scope": handle_fallback,
}


def process_message(session_id: str, text: str) -> dict:
    intent, confidence = classify_intent(text)
    ctx = get_context(session_id)
    handler = HANDLERS.get(intent, handle_fallback)
    response = handler(session_id, text, ctx)
    response["intent"] = intent
    response["confidence"] = round(confidence, 4)
    return response
