import os
import logging
from typing import List, Dict, Any
import json

from fastmcp import FastMCP
from src.mcp_server import startup

from src.connectors.db_access import DBAccess, get_table_view, get_database_info, SMARD_LOCAL

# Create an MCP server
mcp = FastMCP("SMARD-DB-Server")

# Configure logging
logger = logging.getLogger("smard_mcp_server")

# Build DB config from environment, falling back to SMARD_LOCAL defaults
CONFIG = {
        "user": os.getenv("SMARD_USER", SMARD_LOCAL.get("user")),
        "password": os.getenv("SMARD_PASSWORD", SMARD_LOCAL.get("password")),
        "host": os.getenv("SMARD_HOST", SMARD_LOCAL.get("host", "127.0.0.1")),
        "database": os.getenv("SMARD_DB", SMARD_LOCAL.get("database")),
        }
SCHEMA = os.getenv("SMARD_SCHEMA", CONFIG.get("database"))

# Initialize DB access with injected logger and schema
_db: DBAccess | None = None


def _get_db() -> DBAccess:
    global _db
    if _db is None:
        _db = DBAccess(CONFIG, schema=SCHEMA, logger=logger)
    return _db


@mcp.prompt
def ask_about_smard(topic: str) -> str:
    """Generates a user message asking for an explanation of a topic."""
    return f"Smard is a database containing information about electricity production, consumption, prices, and import/export. To access smard w.r.t. '{topic}', use tools to get information about the database, the tables, and corresponding views."


@mcp.tool()
def get_info_about_database() -> str:
    """
    Returns general information about the SMARD database, including its purpose 
    and the type of data it contains (e.g., electricity production, consumption, prices).
    Use this as a starting point to understand the database context.
    """
    return get_database_info()


@mcp.tool()
def get_view_for_table(table_name: str) -> str:
    """
    Returns the recommended view name to use for a given base table. 
    In SMARD, it's often better to query views rather than raw tables for cleaned data.

    Args:
        table_name: The name of the base table (e.g., 'energy_data').
    """
    view = get_table_view(table_name)
    return view


# @mcp.tool()
# def get_table_view_dict() -> str:
#     """Returns the name of the views which shall be used"""
#     data =
#     json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
#     return json_str

@mcp.tool()
def get_tables() -> List[str]:
    """
    Returns a list of all available base tables in the SMARD database schema.
    Use this to discover which datasets are available for querying.
    """
    db = _get_db()
    return db.get_tables()


@mcp.tool()
def get_table_description(table_name: str) -> List[Dict[str, str]]:
    """
    Returns the schema/structure of a specific table, including column names, 
    types, and descriptions. Essential for constructing correct SQL queries.

    Args:
        table_name: The name of the table or view to describe.
    """
    db = _get_db()
    rows = db.get_table_description(table_name)
    desc_dicts = db_rows_to_dict_str(rows)
    return desc_dicts


def db_rows_to_dict_str(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    desc_dicts: List[Dict[str, str]] = [
            {str(k): "" if v is None else str(v) for k, v in dict(row).items()}
            for row in rows
            ]
    return desc_dicts


@mcp.tool()
def execute_sql(sql_statement: str) -> List[Dict[str, str]]:
    """
    Executes a read-only SQL SELECT statement against the SMARD database.
    Always use this tool to fetch actual data after identifying the correct table and columns.

    Args:
        sql_statement: A valid SQL SELECT query. Avoid modifications (INSERT/UPDATE/DELETE).
    """
    db = _get_db()
    try:
        rows = db.execute_sql(sql_statement)
        logger.debug(f"SQL returned {len(rows)} row(s)")
        desc_dicts = db_rows_to_dict_str(rows)
        return desc_dicts
    except Exception as e:
        # Surface error message as a single-row result for tool consumers
        logger.error(f"SQL execution error: {e}")
        return [{"error": str(e)}]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the SMARD MCP Server.")
    parser.add_argument(
            "--port",
            type=int,
            default=3003,
            help="Port to listen on (default: 3003)"
            )
    parser.add_argument(
            "--log-level",
            type=str,
            default="DEBUG",
            help="Logging level (default: DEBUG)"
            )
    args = parser.parse_args()
    startup.main(mcp, args.port, transport="streamable-http", log_level=args.log_level)
