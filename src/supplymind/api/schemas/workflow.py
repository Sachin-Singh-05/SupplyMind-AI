from typing import Any

from pydantic import BaseModel, Field, ConfigDict


# ============================================================
# START WORKFLOW REQUEST
# ============================================================

class WorkflowRunRequest(BaseModel):

    user_query: str = Field(
        ...,
        min_length=5,
        description="Supply chain analysis request"
    )

    procurement_budget: float = Field(
        default=50000,
        gt=0,
        description="Procurement budget in INR"
    )

    procurement_products: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Procurement product records"
    )

    model_config = ConfigDict(
        extra="forbid"
    )


# ============================================================
# WORKFLOW RESPONSE
# ============================================================

class WorkflowRunResponse(BaseModel):

    thread_id: str

    workflow_status: str

    approval_status: str | None = None

    message: str

    result: dict[str, Any] = Field(
        default_factory=dict
    )


# ============================================================
# WORKFLOW STATUS RESPONSE
# ============================================================

class WorkflowStatusResponse(BaseModel):

    thread_id: str

    workflow_status: str

    approval_status: str | None = None

    result: dict[str, Any] = Field(
        default_factory=dict
    )