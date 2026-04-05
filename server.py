import re
from pathlib import Path
import aiosqlite
from mcp.server.fastmcp import FastMCP

DB_PATH = str(Path(__file__).parent / "test.db")

mcp = FastMCP("sql-mcp")


@mcp.tool()
async def list_tables() -> list[str]:
    """Return all table names in the database."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ) as cur:
            rows = await cur.fetchall()
    return [row[0] for row in rows]


@mcp.tool()
async def describe_table(table_name: str) -> list[dict]:
    """Return column metadata for a given table (name, type, nullable, default, pk)."""
    # Prevent injection via table name
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
        raise ValueError(f"Invalid table name: {table_name!r}")
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(f"PRAGMA table_info({table_name})") as cur:
            rows = await cur.fetchall()
    if not rows:
        raise ValueError(f"Table {table_name!r} not found.")
    return [
        {
            "cid": row[0],
            "name": row[1],
            "type": row[2],
            "notnull": bool(row[3]),
            "default_value": row[4],
            "primary_key": bool(row[5]),
        }
        for row in rows
    ]


def _is_select_only(sql: str) -> bool:
    """Return True only if the statement is a single SELECT (no DML/DDL)."""
    stripped = sql.strip().rstrip(";")
    # Reject multi-statement queries
    if ";" in stripped:
        return False
    first_token = stripped.split()[0].upper() if stripped.split() else ""
    return first_token == "SELECT"


@mcp.tool()
async def run_query(sql: str) -> list[dict]:
    """Execute a read-only SELECT query and return results as a list of row dicts.

    Non-SELECT statements are rejected.
    """
    if not _is_select_only(sql):
        raise ValueError(
            "Only SELECT statements are allowed. "
            "The query was rejected because it contains non-SELECT operations."
        )
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(sql) as cur:
            rows = await cur.fetchall()
    return [dict(row) for row in rows]


@mcp.tool()
async def get_sample_rows(table_name: str, limit: int = 5) -> list[dict]:
    """Return up to `limit` sample rows from a table (max 100)."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
        raise ValueError(f"Invalid table name: {table_name!r}")
    limit = max(1, min(limit, 100))
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            f"SELECT * FROM {table_name} LIMIT ?", (limit,)
        ) as cur:
            rows = await cur.fetchall()
    return [dict(row) for row in rows]


@mcp.tool()
async def get_schema_summary() -> str:
    """Return a plain-English summary of every table in the database.

    Covers what each table represents, all column names and types, and which
    columns are foreign keys pointing to which other tables. Call this once to
    understand the full schema without needing to call describe_table repeatedly.
    """
    FOREIGN_KEYS: dict[str, list[tuple[str, str, str]]] = {
        # table -> [(column, ref_table, ref_column), ...]
        "orders":          [("user_id",    "users",    "id")],
        "order_items":     [("order_id",   "orders",   "id"),
                            ("product_id", "products", "id")],
        "support_tickets": [("user_id",    "users",    "id")],
    }

    TABLE_DESCRIPTIONS = {
        "users":            "Registered customers who can place orders and open support tickets.",
        "products":         "The product catalog — items available for purchase, with pricing and stock levels.",
        "orders":           "Top-level purchase records, each belonging to a user.",
        "order_items":      "Individual line items within an order, linking orders to specific products with quantity and price at time of purchase.",
        "support_tickets":  "Customer support requests raised by users, with status and priority tracking.",
    }

    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ) as cur:
            tables = [row[0] for row in await cur.fetchall()]

        sections: list[str] = []
        for table in tables:
            async with db.execute(f"PRAGMA table_info({table})") as cur:
                cols = await cur.fetchall()

            fk_map = {col: (ref_table, ref_col)
                      for col, ref_table, ref_col in FOREIGN_KEYS.get(table, [])}

            description = TABLE_DESCRIPTIONS.get(table, "No description available.")
            lines = [f"## {table}", f"  {description}", "  Columns:"]
            for col in cols:
                _, name, col_type, notnull, default, pk = col
                flags = []
                if pk:
                    flags.append("PRIMARY KEY")
                if notnull and not pk:
                    flags.append("NOT NULL")
                if default is not None:
                    flags.append(f"DEFAULT {default}")
                if name in fk_map:
                    ref_table, ref_col = fk_map[name]
                    flags.append(f"FK -> {ref_table}.{ref_col}")
                flag_str = f"  [{', '.join(flags)}]" if flags else ""
                lines.append(f"    - {name}  {col_type}{flag_str}")

            sections.append("\n".join(lines))

    return "\n\n".join(sections)


if __name__ == "__main__":
    mcp.run()
