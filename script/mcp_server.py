from mcp.server.fastmcp import FastMCP
from tools import query_database

mcp = FastMCP("football-database")

@mcp.tool(name="query_database", description=query_database.description)
def query(sql: str) -> str:
    return query_database.func(sql)      # same read-only protections as the agent

if __name__ == "__main__":
    mcp.run()                            # stdio transport