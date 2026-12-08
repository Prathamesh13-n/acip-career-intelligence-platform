import sqlite3
from contextlib import closing

EXERCISES = {
    "SQL": {
        "id": "order-count",
        "question": (
            "Write one SQLite SELECT returning customer_id and order_count for every customer, "
            "including customers with no orders. Sort by customer_id. Tables: "
            "customers(id, name) and orders(id, customer_id)."
        ),
    },
}

CASES = [
    ("Includes customers with no orders", [(1, "A"), (2, "B")], [(10, 1)], [(1, 1), (2, 0)]),
    ("Counts multiple orders per customer", [(3, "A"), (5, "B")], [(1, 3), (2, 3), (3, 5)], [(3, 2), (5, 1)]),
    ("Handles an empty customer table", [], [], []),
    ("Sorts by customer ID", [(5, "Z"), (2, "A"), (4, "B")], [(1, 4)], [(2, 0), (4, 1), (5, 0)]),
]


def authorize(action, field, detail, database, _source):
    allowed = (
        action == sqlite3.SQLITE_SELECT or
        (action == sqlite3.SQLITE_READ and database in {"main", None}
         and field in {"customers", "orders"}) or
        (action == sqlite3.SQLITE_FUNCTION and detail in {"count", "coalesce", "ifnull", "sum"})
    )
    return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY


def run_case(answer, customers, orders, expected):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER);
        """)
        db.executemany("INSERT INTO customers VALUES (?, ?)", customers)
        db.executemany("INSERT INTO orders VALUES (?, ?)", orders)
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100_000)
        db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 10_000)
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        db.set_authorizer(authorize)
        budget = iter(range(40))
        db.set_progress_handler(lambda: next(budget, None) is None, 1000)
        try:
            cursor = db.execute(answer)
            return [column[0] for column in cursor.description] == ["customer_id", "order_count"] and (
                cursor.fetchmany(len(expected) + 1) == expected
            )
        except (sqlite3.Error, TypeError):
            return False


def grade(answer):
    covered, missing = [], []
    for label, customers, orders, expected in CASES:
        outcome = covered if run_case(answer, customers, orders, expected) else missing
        outcome.append(label)
    return round(100 * len(covered) / len(CASES)), covered, missing
