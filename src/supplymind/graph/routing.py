def route_agents(state):

    selected_agents = state.get(
        "selected_agents",
        []
    )

    routes = []

    agent_mapping = {

        "demand": "demand_agent",

        "inventory": "inventory_agent",

        "supplier": "supplier_agent"

    }

    for agent in selected_agents:

        node = agent_mapping.get(agent)

        if node:

            routes.append(node)

    # Defensive fallback
    if not routes:

        return [
            "demand_agent",
            "inventory_agent",
            "supplier_agent"
        ]

    return routes