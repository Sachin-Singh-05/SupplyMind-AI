import json

from supplymind.tools.supply_chain_tools import INVENTORY_TOOLS


def _tool_map():
    return {tool.name: tool for tool in INVENTORY_TOOLS}


def _call_tool(tools, name, args=None):
    tool = tools.get(name)
    if tool is None:
        raise RuntimeError(f"Required inventory tool '{name}' is not registered.")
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


def inventory_agent(state):
    """
    Deterministic inventory intelligence node.

    Inventory metrics come exclusively from supply_chain_tools.py.
    This node does not recalculate stock, safety-stock, reorder-point,
    or replenishment quantities.
    """
    print("\n[INVENTORY AGENT] Starting analysis...")

    tools = _tool_map()
    tool_results = []
    errors = []

    try:
        raw_summary = _call_tool(tools, "get_inventory_summary")
        summary = _parse_json(raw_summary, "get_inventory_summary")
        tool_results.append({
            "tool": "get_inventory_summary",
            "result": raw_summary
        })
    except Exception as exc:
        summary = None
        errors.append(
            f"Inventory summary retrieval failed: {type(exc).__name__}: {exc}"
        )

    try:
        raw_critical = _call_tool(
            tools, "get_critical_products", {"limit": 20}
        )
        critical_products = _parse_json(
            raw_critical, "get_critical_products"
        )
        tool_results.append({
            "tool": "get_critical_products",
            "result": raw_critical
        })
    except Exception as exc:
        critical_products = None
        errors.append(
            f"Critical product retrieval failed: {type(exc).__name__}: {exc}"
        )

    if summary is None and critical_products is None:
        result = {
            "agent": "INVENTORY AGENT",
            "status": "FAILED",
            "summary": "Inventory intelligence could not be retrieved from the inventory analysis dataset.",
            "tools_called": len(tool_results),
            "tool_results": tool_results,
            "errors": errors,
        }
        print("[INVENTORY AGENT] Failed to retrieve inventory data.")
        return {"inventory_analysis": result, "errors": errors}

    # Narrative uses only values returned by get_inventory_summary.
    lines = ["## Inventory Intelligence Summary"]

    if isinstance(summary, dict):
        total = summary.get("total_products")
        critical = summary.get("critical_products")
        replenishment = summary.get("products_requiring_replenishment")

        if total is not None:
            lines.append(f"- Products analyzed: {total}.")
        if critical is not None:
            lines.append(f"- Critical products: {critical}.")
        if replenishment is not None:
            lines.append(
                f"- Products requiring replenishment: {replenishment}."
            )

        critical_ids = summary.get("critical_product_ids") or []
        reorder_ids = summary.get("reorder_product_ids") or []

        if critical_ids:
            lines.append(
                "- Critical product IDs: " + ", ".join(map(str, critical_ids)) + "."
            )
        if reorder_ids:
            lines.append(
                "- Replenishment-required product IDs: "
                + ", ".join(map(str, reorder_ids)) + "."
            )

    if isinstance(critical_products, list):
        if critical_products:
            lines.append("- Critical product details returned by the inventory tool:")
            for row in critical_products:
                if not isinstance(row, dict):
                    continue
                product_id = row.get("product_id", "Unknown product")
                status = row.get("inventory_status")
                quantity = row.get("recommended_order_quantity")
                detail_parts = []
                if status:
                    detail_parts.append(f"status {status}")
                if quantity is not None:
                    detail_parts.append(
                        f"recommended order quantity {quantity}"
                    )
                suffix = f" ({'; '.join(detail_parts)})" if detail_parts else ""
                lines.append(f"  - {product_id}{suffix}.")
        else:
            lines.append("- The critical-products query returned no records.")

    lines.append(
        "Recommendations: prioritize review of CRITICAL products, then review "
        "the replenishment-required list against purchasing constraints. "
        "The quantities and classifications above are taken from the inventory "
        "analysis tool; this agent does not create purchase orders or execute transactions."
    )

    if errors:
        lines.append("Data limitations: " + " ".join(errors))

    result = {
        "agent": "INVENTORY AGENT",
        "status": "SUCCESS" if not errors else "PARTIAL",
        "summary": "\n".join(lines),
        "tools_called": len(tool_results),
        "tool_results": tool_results,
    }
    if errors:
        result["errors"] = errors

    print(
        f"[INVENTORY AGENT] Completed. Tools called: {len(tool_results)}"
    )
    return {"inventory_analysis": result}
