import json
from datetime import UTC, datetime

from pydantic import SecretStr
from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, create_engine, insert

from medsupply_guardian.core.config import Settings
from medsupply_guardian.jobs.extract_inventory import run_inventory_extraction


def test_inventory_extraction_writes_records_once(tmp_path) -> None:
    database_path = tmp_path / "source.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    engine = create_engine(database_url)
    metadata = MetaData()
    inventory = Table(
        "inventory",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("item_code", String, nullable=False),
        Column("quantity", Integer, nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
    )
    metadata.create_all(engine)

    with engine.begin() as connection:
        connection.execute(
            insert(inventory),
            [
                {
                    "id": 1,
                    "item_code": "SYN-001",
                    "quantity": 15,
                    "updated_at": datetime(2026, 1, 1, tzinfo=UTC),
                },
                {
                    "id": 2,
                    "item_code": "SYN-002",
                    "quantity": 28,
                    "updated_at": datetime(2026, 1, 1, tzinfo=UTC),
                },
            ],
        )
    engine.dispose()

    settings = Settings(
        source_database_url=SecretStr(database_url),
        extract_batch_size=1,
        extract_output_dir=tmp_path / "extracts",
        extract_state_path=tmp_path / "state" / "checkpoint.json",
    )

    first_result = run_inventory_extraction(settings)

    assert first_result.records_written == 2
    records = [
        json.loads(line)
        for line in first_result.output_file.read_text(encoding="utf-8").splitlines()
    ]
    assert [record["item_code"] for record in records] == ["SYN-001", "SYN-002"]
    assert first_result.checkpoint.row_id == 2

    second_result = run_inventory_extraction(settings)

    assert second_result.records_written == 0
