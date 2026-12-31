import sqlite3
from contextlib import closing
from pathlib import Path

from fastmcp import FastMCP

DB_PATH = Path(__file__).resolve().with_name("tickets.db")
mcp = FastMCP("IT Helpdesk")


@mcp.tool
def create_ticket(ticket_id: str, description: str) -> str:
    """Save an approved IT support ticket and return its ID."""
    with closing(sqlite3.connect(DB_PATH)) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    id TEXT PRIMARY KEY,
                    description TEXT NOT NULL
                )
            """)
            connection.execute(
                "INSERT OR IGNORE INTO tickets (id, description) VALUES (?, ?)",
                (ticket_id, description),
            )

    return ticket_id


if __name__ == "__main__":
    mcp.run(transport="stdio")