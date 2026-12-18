"""Creates data/orders.db with 15 seeded edge-case orders. Safe to re-run (it resets the DB)."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "orders.db"

# order_id, customer, item, category, amount_inr, delivered_date, status
# "Today" for the whole project is 2026-12-01 (see src/agent/policy.py AS_OF_DATE).
ORDERS = [
    ("ORD-1001", "Asha",   "Cotton T-Shirt",      "fashion",     799,   "2026-11-20", "delivered"),   # 11d, window 30 -> approve
    ("ORD-1002", "Ravi",   "Bluetooth Earbuds",   "electronics", 2499,  "2026-11-25", "delivered"),   # 6d, window 10  -> approve
    ("ORD-1003", "Meera",  "Smartphone",          "electronics", 24999, "2026-11-28", "delivered"),   # over amount limit -> escalate
    ("ORD-1004", "Kiran",  "Running Shoes",       "fashion",     3200,  "2026-10-15", "delivered"),   # 47d, window 30 -> escalate
    ("ORD-1005", "Divya",  "Mixer Grinder",       "home",        3499,  "2026-11-16", "delivered"),   # exactly 15d -> approve (edge)
    ("ORD-1006", "Arjun",  "Protein Powder",      "grocery",     1800,  "2026-11-29", "delivered"),   # non-returnable -> escalate
    ("ORD-1007", "Sneha",  "Saree",               "fashion",     2100,  "2026-11-01", "delivered"),   # exactly 30d -> approve (edge)
    ("ORD-1008", "Vikram", "Laptop Bag",          "fashion",     1500,  "2026-11-10", "shipped"),     # not delivered -> escalate
    ("ORD-1009", "Lakshmi","Desk Lamp",           "home",        1299,  "2026-11-05", "delivered"),   # 26d, window 15 -> escalate
    ("ORD-1010", "Manoj",  "Power Bank",          "electronics", 1999,  "2026-11-20", "delivered"),   # 11d, window 10 -> escalate (edge)
    ("ORD-1011", "Priya",  "Kurti",               "fashion",     999,   "2026-11-24", "refunded"),   # already refunded -> escalate
    ("ORD-1012", "Suresh", "Cooking Pan Set",     "home",        4800,  "2026-11-27", "delivered"),   # 4d -> approve
    ("ORD-1013", "Anjali", "Gift Card",           "digital",     1000,  "2026-11-30", "delivered"),   # non-returnable -> escalate
    ("ORD-1014", "Rahul",  "Smartwatch",          "electronics", 9999,  "2026-11-24", "delivered"),   # exactly limit, 7d -> approve (edge)
    ("ORD-1015", "Nisha",  "Jeans",               "fashion",     1899,  "2026-11-30", "delivered"),   # 1d -> approve
]


def seed(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer TEXT NOT NULL,
            item TEXT NOT NULL,
            category TEXT NOT NULL,
            amount_inr INTEGER NOT NULL,
            delivered_date TEXT NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE tickets (
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            decision TEXT NOT NULL CHECK (decision IN ('approved','escalated')),
            reason TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?)", ORDERS)
    conn.commit()
    conn.close()


def reset_tickets(db_path: Path = DB_PATH) -> None:
    """Used by the eval: clear tickets and restore order statuses."""
    seed(db_path)


if __name__ == "__main__":
    seed()
    print(f"Seeded {len(ORDERS)} orders into {DB_PATH}")
