from medsupply_guardian.agents.ai_stock_workflow import ai_stock_workflow
from medsupply_guardian.core.config import get_settings
from medsupply_guardian.core.database import create_source_engine
from medsupply_guardian.repositories.inventory import get_inventory_by_id


def main() -> None:
    item_id = 4
    threshold = 50

    # Create a database engine using the project's existing configuration.
    settings = get_settings()
    engine = create_source_engine(settings)

    try:
        # Read one item from PostgreSQL.
        item = get_inventory_by_id(engine, item_id)

        if item is None:
            print(f"Inventory item {item_id} was not found.")
            return

        # Send the database quantity to the existing LangGraph workflow.
        result = ai_stock_workflow.invoke(
            {
                "quantity": item.quantity,
                "threshold": threshold,
            }
        )

        print("Item:", item.item_code)
        print("Quantity:", item.quantity)
        print("Threshold:", threshold)
        print("Status:", result["status"])
        print("AI explanation:", result["message"])

    finally:
        # Release the database engine even if an error occurs.
        engine.dispose()


if __name__ == "__main__":
    main()