
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATABASE_DIR = PROJECT_ROOT / "data" / "processed" / "database"
DATABASE_PATH = DATABASE_DIR / "transactions.sqlite"


def get_connection() -> sqlite3.Connection:
    """Create a connection to the transaction database."""

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=60,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA synchronous=NORMAL")
    connection.execute("PRAGMA foreign_keys=ON")

    return connection


def initialize_database() -> None:
    """Create the transaction table if it does not exist."""

    with get_connection() as connection:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id INTEGER PRIMARY KEY,
                step INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                amount REAL NOT NULL,
                sender_id TEXT NOT NULL,
                old_balance_org REAL NOT NULL,
                new_balance_orig REAL NOT NULL,
                receiver_id TEXT NOT NULL,
                old_balance_dest REAL NOT NULL,
                new_balance_dest REAL NOT NULL
            )
            """
        )

    print("Transaction database initialized.")
    print(f"Database location: {DATABASE_PATH}")


if __name__ == "__main__":
    initialize_database()
