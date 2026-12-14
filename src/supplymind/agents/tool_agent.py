from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from langgraph.graph import (
    StateGraph,
    START,
    END,
    MessagesState
)

from langgraph.prebuilt import (
    ToolNode,
    tools_condition
)

from supplymind.llm import get_llm


MAX_TOOL_CALLS = 4


def run_tool_agent(
    agent_name: str,
    system_prompt: str,
    user_query: str,
    tools: list,
):

    llm = get_llm()

    llm_with_tools = llm.bind_tools(tools)

    # LLM reasoning node
    def agent_node(state: MessagesState):

        messages = state["messages"]

        from supplymind.utils.retry import retry_on_rate_limit

        response = retry_on_rate_limit(
            lambda: llm_with_tools.invoke(
                [
                    SystemMessage(content=system_prompt),
                    *messages,
                ]
            )
        )

        return {
            "messages": [response]
        }

    # Final response without additional tool calls
    def finalize_node(state: MessagesState):

        messages = state["messages"]

        response = llm.invoke(
            [
                SystemMessage(
                    content=(
                        "Provide your final answer using the "
                        "information already available. "
                        "Do not request or execute additional tools. "
                        "If information is incomplete, say so."
                    )
                ),
                *messages,
            ]
        )

        return {
            "messages": [response]
        }

    # Decide whether another tool execution is allowed
    def route_agent(state: MessagesState):

        messages = state["messages"]

        last_message = messages[-1]

        tool_calls = getattr(
            last_message,
            "tool_calls",
            []
        )

        if not tool_calls:
            return END

        executed_calls = sum(
            len(getattr(message, "tool_calls", []))
            for message in messages
        )

        if executed_calls >= MAX_TOOL_CALLS:
            return "finalize"

        return "tools"

    builder = StateGraph(MessagesState)

    builder.add_node("agent", agent_node)

    builder.add_node(
        "tools",
        ToolNode(
            tools,
            handle_tool_errors=True
        )
    )

    builder.add_node(
        "finalize",
        finalize_node
    )

    builder.add_edge(START, "agent")

    builder.add_conditional_edges(
        "agent",
        route_agent,
        {
            "tools": "tools",
            "finalize": "finalize",
            END: END,
        }
    )

    builder.add_edge("tools", "agent")

    builder.add_edge("finalize", END)

    graph = builder.compile()

    result = graph.invoke(
        {
            "messages": [
                HumanMessage(content=user_query)
            ]
        },
        config={
            "recursion_limit": 20
        }
    )

    messages = result["messages"]

    tool_results = [
        message.content
        for message in messages
        if isinstance(message, ToolMessage)
    ]

    final_message = messages[-1]

    return {
        "agent": agent_name,
        "summary": final_message.content,
        "tools_called": len(tool_results),
        "tool_results": tool_results,
    }