import os
import anthropic
from dotenv import load_dotenv
from langchain_tavily import TavilySearch
from f1_session import F1Session
from rag import query_func
import anthropic

load_dotenv()

class Agent:
    def __init__(self):
        self.session = None
        self.current_year = None
        self.current_venue = None
        self.conversation_history = []
        self.tavily_client = TavilySearch(max_results=3)
        self.rag = query_func
        self.client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.tool_def = self._get_tool_definitions()

    def _get_session(self, year, venue):
        if self.session is None or self.session.year != year or self.session.venue != venue:
            self.session = F1Session(year, venue)

    def get_lap_times(self, year, venue, driver):
        self._get_session(year, venue)
        return self.session.get_lap_times(driver)

    def get_tire_strategy(self, year, venue):
        self._get_session(year, venue)
        return self.session.get_tire_strategy()

    def get_pit_stops(self, year, venue):
        self._get_session(year, venue)
        return self.session.get_pit_stops()

    def get_sector_times(self, year, venue):
        self._get_session(year, venue)
        return self.session.get_sector_times()

    def tavily_search(self, query):
        return self.tavily_client.invoke(query)

    def rag_query(self, query):
        return self.rag(query)

    def _get_tool_definitions(self):
        return [
            {
                "name": "get_tire_strategy",
                "description": "Returns tire strategy for all drivers in a race - compounds used, stint lengths, lap numbers",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "year": {"type": "integer", "description": "Race year"},
                        "venue": {"type": "string", "description": "Race venue"}
                    },
                    "required": ["year", "venue"]
                }
            },
            {
                "name": "get_lap_times",
                "description": "Returns lap times and sector times for a specific driver",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "year": {"type": "integer", "description": "Race year"},
                        "venue": {"type": "string", "description": "Race venue"},
                        "driver": {"type": "string", "description": "Driver abbreviation e.g. VER, LEC"}
                    },
                    "required": ["year", "venue", "driver"]
                }
            },
            {
                "name": "get_pit_stops",
                "description": "Returns pit stop durations for all drivers",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "year": {"type": "integer", "description": "Race year"},
                        "venue": {"type": "string", "description": "Race venue"}
                    },
                    "required": ["year", "venue"]
                }
            },
            {
                "name": "get_sector_times",
                "description": "Returns sector times for all drivers",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "year": {"type": "integer", "description": "Race year"},
                        "venue": {"type": "string", "description": "Race venue"}
                    },
                    "required": ["year", "venue"]
                }
            },
            {
                "name": "tavily",
                "description": "Searches the web for current information",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "rag_query",
                "description": "Searches race reports and returns relevant context",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"}
                    },
                    "required": ["query"]
                }
            }
        ]

    def _execute_tool(self, tool_name, tool_input):
        if tool_name == "get_tire_strategy":
            return self.get_tire_strategy(tool_input["year"], tool_input["venue"]).to_string()
        elif tool_name == "get_lap_times":
            return self.get_lap_times(tool_input["year"], tool_input["venue"], tool_input["driver"]).to_string()
        elif tool_name == "get_pit_stops":
            return self.get_pit_stops(tool_input["year"], tool_input["venue"]).to_string()
        elif tool_name == "get_sector_times":
            return self.get_sector_times(tool_input["year"], tool_input["venue"]).to_string()
        elif tool_name == "tavily":
            return self.tavily_search(tool_input["query"])
        elif tool_name == "rag_query":
            return self.rag_query(tool_input["query"])
        else:
            return "No tool present for this task"
            
    def run(self, question):
        self.conversation_history.append({"role": "user", "content": question})
        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            tools=self.tool_def,
            messages=self.conversation_history
        )
        while response.stop_reason == "tool_use":
            self.conversation_history.append({"role": "assistant", "content": response.content})
            
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    tool_result = self._execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": str(tool_result)
                    })
            
            self.conversation_history.append({
                "role": "user",
                "content": tool_results
            })
            
            response = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                tools=self.tool_def,
                messages=self.conversation_history
            )
        return response.content[0].text


if __name__ == "__main__":
    agent = Agent()
    result = agent.run("Who won the 2025 Bahrain Grand Prix and what tire strategy did they use?")
    print(result)