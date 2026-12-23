from medsupply_guardian.agents.ai_stock_workflow import ai_stock_workflow


def main() -> None:
    result = ai_stock_workflow.invoke(
        {
            "quantity": 35,
            "threshold": 50,
        }
    )

    print("Status:", result["status"])
    print("AI explanation:", result["message"])


if __name__ == "__main__":
    main()