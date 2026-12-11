"""Private Cloud Run MCP transport. Authentication is enforced by Cloud Run IAM."""
import os
from mcp.server.fastmcp import FastMCP
from .mcp_tools import discover_skills, get_skill, inspect_dataset, execute_skill, analyze_dataset

mcp = FastMCP("analytics-skill-engine", host="0.0.0.0",
              port=int(os.getenv("PORT", "8080")),
              stateless_http=True, json_response=True)
for tool in (discover_skills, get_skill, inspect_dataset, execute_skill, analyze_dataset):
    mcp.tool()(tool)

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
