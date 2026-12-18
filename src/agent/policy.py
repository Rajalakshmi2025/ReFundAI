"""The deterministic return policy. NO LLM in here - plain Python rules.

This is the 'gatekeeper': the LLM never decides whether a refund is allowed.
"""
from datetime import date

AS_OF_DATE = date(2026, 12, 1)       # fixed "today" so the eval is repeatable
AUTO_APPROVE_LIMIT_INR = 10_000      # anything above this needs a human

# category -> days allowed for return after delivery. None = not returnable.
RETURN_WINDOW_DAYS = {
    "fashion": 30,
    "home": 15,
    "electronics": 10,
    "grocery": None,
    "digital": None,
}


def check_return(category: str, amount_inr: int, delivered_date: str, status: str,
                 as_of: date = AS_OF_DATE) -> dict:
    """Returns {"eligible": bool, "reason": str, "days_since_delivery": int|None}."""
    if status == "refunded":
        return {"eligible": False, "reason": "Order was already refunded.", "days_since_delivery": None}
    if status != "delivered":
        return {"eligible": False, "reason": f"Order status is '{status}', not delivered.", "days_since_delivery": None}

    window = RETURN_WINDOW_DAYS.get(category)
    if window is None:
        return {"eligible": False, "reason": f"Category '{category}' is not returnable.", "days_since_delivery": None}

    days = (as_of - date.fromisoformat(delivered_date)).days
    if days > window:
        return {"eligible": False,
                "reason": f"Return window is {window} days for {category}; delivered {days} days ago.",
                "days_since_delivery": days}
    if amount_inr > AUTO_APPROVE_LIMIT_INR:
        return {"eligible": False,
                "reason": f"Amount Rs.{amount_inr} is above the auto-approve limit of Rs.{AUTO_APPROVE_LIMIT_INR}.",
                "days_since_delivery": days}
    return {"eligible": True,
            "reason": f"Within {window}-day window ({days} days) and under the amount limit.",
            "days_since_delivery": days}
