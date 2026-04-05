"""
Connects to server.py via stdio (same transport as MCP Inspector / Claude Desktop),
lists all registered tools, then calls each one and prints results.
"""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


SERVER = StdioServerParameters(command=sys.executable, args=["server.py"])

SEP = "-" * 60


async def call(session: ClientSession, name: str, args: dict = {}):
    result = await session.call_tool(name, args)
    if result.isError:
        raise RuntimeError(result.content[0].text if result.content else "unknown error")
    # FastMCP may split a list return value into one content block per item,
    # or return the whole thing as a single JSON blob — handle both.
    texts = [c.text for c in result.content if hasattr(c, "text")]
    if not texts:
        return "(no output)"
    if len(texts) == 1:
        try:
            parsed = json.loads(texts[0])
            return json.dumps(parsed, indent=2)
        except (json.JSONDecodeError, TypeError):
            return texts[0]
    # Multiple blocks: try to parse each as JSON and collect into a list
    items = []
    for t in texts:
        try:
            items.append(json.loads(t))
        except (json.JSONDecodeError, TypeError):
            items.append(t)
    return json.dumps(items, indent=2)


async def main():
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # ── 1. List registered tools ──────────────────────────────
            tools_result = await session.list_tools()
            tools = tools_result.tools
            print(f"\n{'='*60}")
            print(f"  REGISTERED TOOLS  ({len(tools)} found)")
            print(f"{'='*60}")
            for t in tools:
                print(f"  ✓  {t.name}")
                print(f"       {t.description.splitlines()[0]}")
            print()

            expected = {"list_tables", "describe_table", "run_query",
                        "get_sample_rows", "get_schema_summary"}
            found = {t.name for t in tools}
            missing = expected - found
            if missing:
                print(f"  MISSING tools: {missing}")
            else:
                print("  All 5 expected tools are registered.")

            # ── 2. list_tables ────────────────────────────────────────
            print(f"\n{SEP}\nTOOL: list_tables()\n{SEP}")
            print(await call(session, "list_tables"))

            # ── 3. describe_table ─────────────────────────────────────
            print(f"\n{SEP}\nTOOL: describe_table(table_name='order_items')\n{SEP}")
            print(await call(session, "describe_table", {"table_name": "order_items"}))

            # ── 4. run_query ──────────────────────────────────────────
            print(f"\n{SEP}\nTOOL: run_query — top 5 orders with user names\n{SEP}")
            sql = """
                SELECT o.id, u.name AS customer, o.product, o.amount, o.created_at
                FROM orders o JOIN users u ON o.user_id = u.id
                ORDER BY o.created_at DESC LIMIT 5
            """
            print(await call(session, "run_query", {"sql": sql}))

            # ── 4b. run_query rejection ───────────────────────────────
            print(f"\n{SEP}\nTOOL: run_query — non-SELECT rejection test\n{SEP}")
            try:
                await call(session, "run_query", {"sql": "DROP TABLE users"})
                print("  FAIL: DROP TABLE was not rejected!")
            except RuntimeError as e:
                print(f"  PASS — correctly rejected with error:\n  {e}")

            # ── 5. get_sample_rows ────────────────────────────────────
            print(f"\n{SEP}\nTOOL: get_sample_rows(table_name='products', limit=4)\n{SEP}")
            print(await call(session, "get_sample_rows",
                             {"table_name": "products", "limit": 4}))

            # ── 6. get_schema_summary ─────────────────────────────────
            print(f"\n{SEP}\nTOOL: get_schema_summary()\n{SEP}")
            print(await call(session, "get_schema_summary"))


asyncio.run(main())
