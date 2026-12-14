from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime, timezone
from pydantic import BaseModel, Field, model_validator

class PurchaseOrderLine(BaseModel):

    product_id: str

    product_name: str

    quantity: int = Field(gt=0)

    unit_cost: float = Field(ge=0)

    line_total: float = Field(ge=0)


class PurchaseOrderDraft(BaseModel):

    model_config = ConfigDict(extra="forbid")

    purchase_order_id: str

    supplier_id: str

    supplier_name: str

    lines: list[PurchaseOrderLine]

    currency: str = "INR"

    subtotal: float = Field(ge=0)

    total_amount: float = Field(ge=0)

    budget_limit: float = Field(gt=0)

    supplier_risk_category: str = "UNKNOWN"

    source: str = "SYNTHETIC_DATA"

    status: Literal[
        "DRAFT",
        "PENDING_APPROVAL",
        "APPROVED",
        "REJECTED",
        "EXECUTED"
    ] = "DRAFT"

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ApprovalDecision(BaseModel):

    decision: Literal[
        "APPROVE",
        "REJECT",
        "MODIFY"
    ]

    reviewer: str = Field(min_length=2)

    comments: str = ""

    # Optional modifications.
    # Key = product_id
    # Value = new quantity
    modified_quantities: dict[str, int] = Field(
        default_factory=dict
    )

    @model_validator(mode="after")
    def validate_decision(self):

        if self.decision == "MODIFY":

            if not self.modified_quantities:
                raise ValueError(
                    "MODIFY requires at least one quantity change."
                )

            for product_id, quantity in self.modified_quantities.items():

                if quantity <= 0:
                    raise ValueError(
                        f"Invalid quantity for product {product_id}"
                    )

        elif self.modified_quantities:

            raise ValueError(
                "Quantity modifications are only allowed with MODIFY."
            )

        return self


class ProcurementExecutionResult(BaseModel):

    purchase_order_id: str

    execution_status: Literal[
        "EXECUTED",
        "REJECTED",
        "FAILED",
        "SIMULATED"
    ]

    message: str

    executed_at: datetime | None = None