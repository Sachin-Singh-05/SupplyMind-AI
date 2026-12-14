from typing import Literal

from pydantic import BaseModel, Field


AgentName = Literal[
    "demand",
    "inventory",
    "supplier"
]


class SupervisorDecision(BaseModel):

    selected_agents: list[AgentName] = Field(
        min_length=1,
        description=(
            "List of agents that should execute "
            "to answer the user's request."
        )
    )

    reasoning: str = Field(
        description=(
            "Explain why these agents were selected."
        )
    )