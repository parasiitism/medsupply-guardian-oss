from typing import Literal, NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph


class StockState(TypedDict):
    """Information shared between workflow steps."""

    quantity: int
    threshold: int
    status: NotRequired[Literal["low_stock", "stock_ok"]]
    message: NotRequired[str]


def check_stock(state: StockState) -> dict:
    """Compare quantity with the threshold."""

    quantity = state["quantity"]
    threshold = state["threshold"]

    if quantity < 0 or threshold < 0:
        raise ValueError("Quantity and threshold must be non-negative.")

    if quantity <= threshold:
        return {"status": "low_stock"}

    return {"status": "stock_ok"}


def create_message(state: StockState) -> dict:
    """Create a simple explanation."""

    if state["status"] == "low_stock":
        message = (
            f"Low stock: quantity is {state['quantity']} "
            f"and the threshold is {state['threshold']}."
        )
    else:
        message = (
            f"Stock is okay: quantity is {state['quantity']} "
            f"and the threshold is {state['threshold']}."
        )

    return {"message": message}


builder = StateGraph(StockState)

builder.add_node("check_stock", check_stock)
builder.add_node("create_message", create_message)

builder.add_edge(START, "check_stock")
builder.add_edge("check_stock", "create_message")
builder.add_edge("create_message", END)

stock_workflow = builder.compile()