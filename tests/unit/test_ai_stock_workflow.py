from unittest.mock import Mock

from langchain_core.messages import AIMessage

from medsupply_guardian.agents.ai_stock_workflow import ai_stock_workflow


def test_ai_workflow_preserves_stock_result(monkeypatch) -> None:
    fake_model = Mock()
    fake_model.invoke.return_value = AIMessage(
        content="The stock quantity is below the threshold."
    )

    monkeypatch.setattr(
        "medsupply_guardian.agents.ai_stock_workflow.ChatOllama",
        lambda **kwargs: fake_model,
    )

    result = ai_stock_workflow.invoke(
        {
            "quantity": 35,
            "threshold": 50,
        }
    )

    assert result["status"] == "low_stock"
    assert result["message"] == "The stock quantity is below the threshold."
    fake_model.invoke.assert_called_once()