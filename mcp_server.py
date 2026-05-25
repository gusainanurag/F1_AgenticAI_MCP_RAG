from mcp.server.fastmcp import FastMCP
from agent import Agent

mcp = FastMCP("F1mcpserver")
agent = Agent()

@mcp.tool()
async def get_tire_strategy(year: int, venue: str) -> str:
    return agent.get_tire_strategy(year, venue).to_string()

@mcp.tool()
async def get_lap_times(year: int, venue: str, driver: str) -> str:
    return agent.get_lap_times(year, venue, driver).to_string()

@mcp.tool()
async def get_pit_stops(year: int, venue: str) -> str:
    return agent.get_pit_stops(year, venue).to_string()

@mcp.tool()
async def get_sector_times(year: int, venue: str) -> str:
    return agent.get_sector_times(year, venue).to_string()

@mcp.tool()
async def rag_query(query: str) -> str:
    results = agent.rag_query(query)
    return str(results)


def main():
    # Initialize and run the server
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()