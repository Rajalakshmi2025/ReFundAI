"""Prompts. Version number is logged so you can mirror them in Langfuse Prompt Management."""
PROMPT_VERSION = "v1"

EXTRACT_REASON_PROMPT = """You help a refund desk. Read the customer's message and write ONE short
sentence (max 15 words) stating why they want a return. Do not add anything else.

Customer message: {message}"""

REPLY_PROMPT = """You are a polite refund-desk assistant. Write a short reply (2-3 sentences) to the customer.
You MUST follow the decision below exactly. Do NOT change it, do NOT promise anything else, do NOT invent numbers.

Order: {order_id}
Decision: {decision}   (approved = refund is approved; escalated = a human agent will review it)
Reason: {reason}

Reply:"""
