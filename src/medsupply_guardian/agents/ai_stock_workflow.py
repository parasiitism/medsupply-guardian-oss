from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph

from medsupply_guardian.agents.stock_workflow import StockState, check_stock


def create_ai_message(state: StockState) -> dict:
    """Ask the local model to explain the stock-check result."""

    model = ChatOllama(
        model="qwen2.5:1.5b",
        temperature=0,
    )

    response = model.invoke(
        [
            (
                "system",
                "Explain the provided inventory facts in one short sentence. "
                "Do not invent sales, supplier, medical, or demand information.",
            ),
            (
                "human",
                f"Quantity: {state['quantity']}. "
                f"Threshold: {state['threshold']}. "
                f"Status: {state['status']}.",
            ),
        ]
    )

    if not isinstance(response.content, str) or not response.content.strip():
        raise ValueError("The model did not return a text explanation.")

    return {"message": response.content.strip()}


builder = StateGraph(StockState)

builder.add_node("check_stock", check_stock)
builder.add_node("create_ai_message", create_ai_message)

builder.add_edge(START, "check_stock")
builder.add_edge("check_stock", "create_ai_message")
builder.add_edge("create_ai_message", END)

ai_stock_workflow = builder.compile()