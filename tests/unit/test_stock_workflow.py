from medsupply_guardian.agents.stock_workflow import stock_workflow
import pytest

def test_workflow_reports_low_stock() -> None:
    result = stock_workflow.invoke(
        {
            "quantity": 35,
            "threshold": 50,
        }
    )

    assert result["status"] == "low_stock"
    assert result["message"] == "Low stock: quantity is 35 and the threshold is 50."

def test_workflow_reports_stock_ok() -> None:
    result = stock_workflow.invoke(
        {
            "quantity": 75,
            "threshold": 50,
        }
    )

    assert result["status"] == "stock_ok"
    assert "Stock is okay" in result["message"]


def test_workflow_treats_threshold_as_low_stock() -> None:
    result = stock_workflow.invoke(
        {
            "quantity": 50,
            "threshold": 50,
        }
    )

    assert result["status"] == "low_stock"


def test_workflow_rejects_negative_quantity() -> None:
    with pytest.raises(ValueError):
        stock_workflow.invoke(
            {
                "quantity": -1,
                "threshold": 50,
            }
        )