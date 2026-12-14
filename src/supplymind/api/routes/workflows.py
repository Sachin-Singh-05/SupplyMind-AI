from fastapi import APIRouter, HTTPException

from supplymind.api.schemas.workflow import (
    WorkflowRunRequest,
    WorkflowRunResponse,
    WorkflowStatusResponse
)

from supplymind.api.services.workflow_service import (
    start_workflow,
    get_workflow_status
)


router = APIRouter(
    prefix="/api/workflows",
    tags=["Workflows"]
)


# ============================================================
# START WORKFLOW
# ============================================================

@router.post(
    "/run",
    response_model=WorkflowRunResponse
)
def run_supply_chain_workflow(
    request: WorkflowRunRequest
):

    try:

        result = start_workflow(

            user_query=request.user_query,

            procurement_budget=request.procurement_budget,

            procurement_products=request.procurement_products

        )

        return {

            "thread_id": result["thread_id"],

            "workflow_status": result["workflow_status"],

            "approval_status": result["approval_status"],

            "message": (
                "Workflow paused for human approval."
                if result["workflow_status"] == "WAITING_FOR_APPROVAL"
                else "Workflow execution finished."
            ),

            "result": result

        }

    except Exception as e:

        print("[API] Workflow execution error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="Supply chain workflow execution failed."
        )


# ============================================================
# GET WORKFLOW STATUS
# ============================================================

@router.get(
    "/{thread_id}",
    response_model=WorkflowStatusResponse
)
def workflow_status(thread_id: str):

    try:

        result = get_workflow_status(
            thread_id
        )

        if result is None:

            raise HTTPException(
                status_code=404,
                detail="Workflow not found."
            )

        return result

    except HTTPException:

        raise

    except Exception as e:

        print("[API] Status retrieval error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve workflow status."
        )