import json

from supplymind.tools.supply_chain_tools import SUPPLIER_TOOLS


def _tool_map():
    return {tool.name: tool for tool in SUPPLIER_TOOLS}


def _call_tool(tools, name, args=None):
    tool = tools.get(name)
    if tool is None:
        raise RuntimeError(f"Required supplier tool '{name}' is not registered.")
    return tool.invoke(args or {})


def _parse_json(value, tool_name):
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"{tool_name} returned data that was not valid JSON: {value!r}"
        ) from exc


def supplier_agent(state):
    """
    Deterministic supplier intelligence node.

    Tool execution is explicit rather than left to an LLM tool-call decision.
    This guarantees that the supplier summary and weakest suppliers are
    retrieved before a narrative is produced.
    """
    print("\n[SUPPLIER AGENT] Starting analysis...")

    tools = _tool_map()
    tool_results = []
    errors = []

    # Run the two core supplier intelligence tools explicitly.
    try:
        raw_summary = _call_tool(tools, "get_supplier_summary")
        summary = _parse_json(raw_summary, "get_supplier_summary")
        tool_results.append({
            "tool": "get_supplier_summary",
            "result": raw_summary
        })
    except Exception as exc:
        summary = None
        errors.append(f"Supplier summary retrieval failed: {type(exc).__name__}: {exc}")

    try:
        raw_lowest = _call_tool(
            tools, "get_lowest_scoring_suppliers", {"limit": 5}
        )
        lowest_suppliers = _parse_json(
            raw_lowest, "get_lowest_scoring_suppliers"
        )
        tool_results.append({
            "tool": "get_lowest_scoring_suppliers",
            "result": raw_lowest
        })
    except Exception as exc:
        lowest_suppliers = None
        errors.append(
            f"Lowest-scoring supplier retrieval failed: "
            f"{type(exc).__name__}: {exc}"
        )

    if summary is None and lowest_suppliers is None:
        result = {
            "agent": "SUPPLIER AGENT",
            "status": "FAILED",
            "summary": "Supplier intelligence could not be retrieved from the supplier analysis dataset.",
            "tools_called": len(tool_results),
            "tool_results": tool_results,
            "errors": errors,
        }
        print("[SUPPLIER AGENT] Failed to retrieve supplier data.")
        return {"supplier_analysis": result, "errors": errors}

    # Build narrative only from fields actually returned by the tools.
    lines = ["## Supplier Intelligence Summary"]

    if isinstance(summary, dict):
        total = summary.get("total_suppliers")
        average = summary.get("average_supplier_score")
        categories = summary.get("supplier_categories") or {}
        high_risk = summary.get("high_risk_suppliers") or []

        if total is not None:
            lines.append(f"- Suppliers analyzed: {total}.")
        if average is not None:
            lines.append(f"- Average supplier score: {average}.")
        if categories:
            category_text = ", ".join(
                f"{category}: {count}"
                for category, count in sorted(categories.items())
            )
            lines.append(f"- Supplier categories: {category_text}.")
        if high_risk:
            lines.append(
                "- Suppliers classified HIGH_RISK: "
                + ", ".join(map(str, high_risk))
                + "."
            )
        elif "high_risk_suppliers" in summary:
            lines.append("- No suppliers were classified HIGH_RISK in this dataset.")

    if isinstance(lowest_suppliers, list):
        if lowest_suppliers:
            lines.append("- Lowest-scoring suppliers returned by the analysis:")
            for row in lowest_suppliers:
                if not isinstance(row, dict):
                    continue
                supplier_id = row.get("supplier_id", "Unknown supplier")
                score = row.get("supplier_score")
                category = row.get("supplier_category")
                details = []
                if score is not None:
                    details.append(f"score {score}")
                if category:
                    details.append(f"category {category}")
                suffix = f" ({', '.join(details)})" if details else ""
                lines.append(f"  - {supplier_id}{suffix}.")
        else:
            lines.append("- The lowest-scoring supplier query returned no records.")

    lines.append(
        "Interpretation: supplier scores and categories are the project's "
        "deterministic scoring outputs; they are not probabilities of supplier failure."
    )

    if errors:
        lines.append(
            "Data limitations: " + " ".join(errors)
        )

    result = {
        "agent": "SUPPLIER AGENT",
        "status": "SUCCESS" if not errors else "PARTIAL",
        "summary": "\n".join(lines),
        "tools_called": len(tool_results),
        "tool_results": tool_results,
    }
    if errors:
        result["errors"] = errors

    print(
        f"[SUPPLIER AGENT] Completed. Tools called: {len(tool_results)}"
    )
    return {"supplier_analysis": result}
