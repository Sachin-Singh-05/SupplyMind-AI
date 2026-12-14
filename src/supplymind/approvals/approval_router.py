def route_after_approval(state):

    status = state.get("approval_status")

    if status == "APPROVED":
        return "execute"

    elif status == "REJECTED":
        return "rejected"

    elif status == "MODIFICATION_REQUIRED":
        return "modify"

    else:
        return "blocked"


def route_after_revalidation(state):

    validation = state.get(
        "policy_validation",
        {}
    )

    if (
        state.get("approval_status") == "PENDING_APPROVAL"
        and validation.get("valid") is True
    ):

        return "approval"

    return "blocked"