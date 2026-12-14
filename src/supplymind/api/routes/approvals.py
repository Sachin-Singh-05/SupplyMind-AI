from fastapi import APIRouter, HTTPException

from supplymind.approvals.schemas import ApprovalDecision

from supplymind.api.services.workflow_service import (
    get_pending_approval,
    submit_approval
)


router = APIRouter(
    prefix="/api/workflows",
    tags=["Human Approval"]
)


# ============================================================
# GET PENDING APPROVAL
# ============================================================

@router.get("/{thread_id}/approval")
def retrieve_pending_approval(thread_id: str):

    try:

        result = get_pending_approval(
            thread_id
        )

        if result is None:

            raise HTTPException(
                status_code=404,
                detail="Workflow not found."
            )

        if not result["approval_pending"]:

            raise HTTPException(
                status_code=409,
                detail="Workflow is not waiting for approval."
            )

        return result

    except HTTPException:

        raise

    except Exception as e:

        print(
            "[API] Approval retrieval error:",
            str(e)
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve approval request."
        )


# ============================================================
# SUBMIT APPROVAL DECISION
# ============================================================

@router.post("/{thread_id}/approval")
def submit_human_approval(
    thread_id: str,
    decision: ApprovalDecision
):

    try:

        result = submit_approval(

            thread_id=thread_id,

            decision=decision

        )

        if result is None:

            raise HTTPException(
                status_code=404,
                detail="Workflow not found."
            )

        if result.get("conflict"):

            raise HTTPException(
                status_code=409,
                detail=result["message"]
            )

        return {

            "thread_id": thread_id,

            "workflow_status": result["workflow_status"],

            "approval_status": result["approval_status"],

            "message": (
                "Approval decision submitted successfully."
            ),

            "result": result

        }

    except HTTPException:

        raise

    except Exception as e:

        print(
            "[API] Approval submission error:",
            str(e)
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to process approval decision."
        )