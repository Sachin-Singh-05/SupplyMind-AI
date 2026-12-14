from langchain.messages import SystemMessage, HumanMessage

from supplymind.llm import get_llm
from supplymind.graph.schemas import SupervisorDecision


SUPERVISOR_PROMPT = """

You are the Supervisor Agent of SupplyMind AI.

SupplyMind AI is an autonomous supply chain
intelligence and management platform.

Your responsibility is to understand user requests
and decide which specialized agents should execute.

AVAILABLE AGENTS:

1. demand
   Responsible for:
   - Historical sales analysis
   - Demand trends
   - Demand forecasting
   - Sales growth analysis

2. inventory
   Responsible for:
   - Inventory analysis
   - Stock shortages
   - Safety stock
   - Reorder requirements
   - Inventory optimization

3. supplier
   Responsible for:
   - Supplier reliability
   - Supplier quality
   - Delivery performance
   - Supplier risk analysis

ROUTING RULES:

- Select only agents relevant to the request.
- Multiple agents may be selected.
- If the user requests complete supply chain analysis,
  select all three agents.
- If demand and inventory are both relevant,
  select both agents.
- If the user requests supplier analysis,
  select the supplier agent.
- Never invent an agent.
- Do not execute business actions.
- Do not generate purchase orders.
- Explain your routing decision.

Return a structured decision matching the schema.

"""


def supervisor_agent(state):

    print("\n[LLM SUPERVISOR] Understanding user request...")

    llm = get_llm()

    structured_llm = llm.with_structured_output(
        SupervisorDecision,
        method="function_calling"
    )

    query = state["user_query"]

    try:

        decision = structured_llm.invoke([

            SystemMessage(
                content=SUPERVISOR_PROMPT
            ),

            HumanMessage(
                content=query
            )

        ])

        print(
            "[LLM SUPERVISOR] Selected agents:",
            decision.selected_agents
        )

        print(
            "[LLM SUPERVISOR] Reasoning:",
            decision.reasoning
        )

        return {

            "selected_agents": decision.selected_agents,

            "supervisor_reasoning": decision.reasoning

        }

    except Exception as e:

        print(
            "[LLM SUPERVISOR] Error:",
            str(e)
        )

        # Safe fallback: run all available analysis agents
        return {

            "selected_agents": [
                "demand",
                "inventory",
                "supplier"
            ],

            "supervisor_reasoning": (
                "LLM routing failed. "
                "Using fallback full analysis."
            ),

            "warnings": [
                f"Supervisor fallback: {str(e)}"
            ]

        }