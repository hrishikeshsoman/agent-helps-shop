"""In-memory session context store for multi-turn conversation."""

_sessions: dict = {}


def get_context(session_id: str) -> dict:
    if session_id not in _sessions:
        _sessions[session_id] = {
            "last_search_results": [],   # ordered product IDs from last search
            "focused_product": None,     # most recently discussed product ID
            "last_intent": None,
            "cart_items_listed": [],     # ordered product IDs from last view_cart
        }
    return _sessions[session_id]


def update_context(session_id: str, **kwargs) -> None:
    ctx = get_context(session_id)
    ctx.update(kwargs)
