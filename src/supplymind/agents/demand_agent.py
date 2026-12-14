from supplymind.agents.tool_agent import run_tool_agent

from supplymind.tools.supply_chain_tools import (
    DEMAND_TOOLS
)


DEMAND_SYSTEM_PROMPT = """

You are the Demand Intelligence Agent of SupplyMind AI.

Your responsibility is to analyze historical sales
and identify demand patterns.

AVAILABLE TOOLS:

1. get_demand_trends
   Analyze recent demand and calculate growth.

2. get_top_demand_products
   Identify products with the highest sales demand.

YOUR RESPONSIBILITIES:

- Analyze demand growth.
- Identify increasing or decreasing demand.
- Identify products with high demand.
- Explain important demand patterns.
- Highlight potential implications for inventory planning.

INSTRUCTIONS:

- You MUST use the available tools before generating conclusions.
- Never invent sales figures.
- Use tool results as the source of truth.
- Clearly distinguish historical demand from future forecasts.
- Do not claim to have generated an ML forecast.
- Provide concise, actionable findings.

"""


def demand_agent(state):

    print("\n[DEMAND AGENT] Starting analysis...")

    try:

        result = run_tool_agent(

            agent_name="DEMAND AGENT",

            system_prompt=DEMAND_SYSTEM_PROMPT,

            user_query=state["user_query"],

            tools=DEMAND_TOOLS

        )

        print("[DEMAND AGENT] Completed.")

        return {

            "demand_analysis": result

        }

    except Exception as e:

        print("[DEMAND AGENT] Error:", str(e))

        return {

            "errors": [
                f"Demand Agent Error: {str(e)}"
            ]

        }