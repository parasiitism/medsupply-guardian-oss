"""Incrementally extract inventory records from a SQL database to NDJSON files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog
from sqlalchemy import MetaData, Table, and_, bindparam, create_engine, or_, select
from sqlalchemy.engine import Engine

from medsupply_guardian.core.config import Settings, get_settings
from medsupply_guardian.core.logging import configure_logging

logger = structlog.get_logger(__name__)

_INITIAL_CHECKPOINT = datetime(1970, 1, 1, tzinfo=UTC)
_REQUIRED_COLUMNS = {"id", "item_code", "quantity", "updated_at"}


class ExtractionConfigurationError(ValueError):
    """Raised when the source database cannot be safely extracted."""


@dataclass(frozen=True)
class Checkpoint:
    """The last successfully persisted record from the source database."""

    updated_at: datetime
    row_id: int


@dataclass(frozen=True)
class ExtractionResult:
    """Summary of a completed extraction run."""

    records_written: int
    output_file: Path
    checkpoint: Checkpoint


def _normalise_timestamp(value: object) -> datetime:
    if isinstance(value, str):
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    elif isinstance(value, datetime):
        timestamp = value
    else:
        message = f"Expected a datetime-compatible value, received {type(value).__name__}."
        raise ExtractionConfigurationError(message)

    if timestamp.tzinfo is None:
        return timestamp.replace(tzinfo=UTC)
    return timestamp.astimezone(UTC)


def load_checkpoint(path: Path) -> Checkpoint:
    """Load the checkpoint, or return a first-run checkpoint when none exists."""
    if not path.exists():
        return Checkpoint(updated_at=_INITIAL_CHECKPOINT, row_id=0)

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return Checkpoint(
            updated_at=_normalise_timestamp(payload["updated_at"]),
            row_id=int(payload["row_id"]),
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        message = f"Invalid extraction checkpoint: {path}"
        raise ExtractionConfigurationError(message) from error


def save_checkpoint(path: Path, checkpoint: Checkpoint) -> None:
    """Atomically persist a checkpoint after its records are written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(f"{path.suffix}.tmp")
    temporary_path.write_text(
        json.dumps(
            {
                "updated_at": checkpoint.updated_at.isoformat(),
                "row_id": checkpoint.row_id,
            },
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    temporary_path.replace(path)


def _json_default(value: object) -> str:
    if isinstance(value, datetime):
        return _normalise_timestamp(value).isoformat()
    return str(value)


def write_records(path: Path, records: list[dict[str, Any]]) -> None:
    """Append a batch of records as newline-delimited JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as output_file:
        for record in records:
            output_file.write(json.dumps(record, default=_json_default, sort_keys=True))
            output_file.write("\n")


def load_inventory_table(engine: Engine, table_name: str) -> Table:
    """Reflect and validate the fixed-shape inventory source table."""
    table = Table(table_name, MetaData(), autoload_with=engine)
    missing_columns = _REQUIRED_COLUMNS.difference(table.c.keys())
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        message = f"Source table {table_name!r} is missing required columns: {missing}."
        raise ExtractionConfigurationError(message)
    return table


def build_inventory_query(source_table: Table):
    """Create a portable, checkpoint-aware query for the inventory table."""
    return (
        select(
            source_table.c.id,
            source_table.c.item_code,
            source_table.c.quantity,
            source_table.c.updated_at,
        )
        .where(
            or_(
                source_table.c.updated_at > bindparam("last_updated_at"),
                and_(
                    source_table.c.updated_at == bindparam("last_updated_at"),
                    source_table.c.id > bindparam("last_row_id"),
                ),
            )
        )
        .order_by(source_table.c.updated_at, source_table.c.id)
        .limit(bindparam("batch_size"))
    )


def run_inventory_extraction(settings: Settings) -> ExtractionResult:
    """Extract unseen inventory records and persist an atomic progress checkpoint."""
    if settings.source_database_url is None:
        message = "MSG_SOURCE_DATABASE_URL must be configured before running the extractor."
        raise ExtractionConfigurationError(message)

    engine = create_engine(
        settings.source_database_url.get_secret_value(),
        pool_pre_ping=True,
        pool_recycle=1800,
    )
    checkpoint = load_checkpoint(settings.extract_state_path)
    output_file = settings.extract_output_dir / (
        f"inventory-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.ndjson"
    )
    records_written = 0

    try:
        source_table = load_inventory_table(engine, settings.extract_source_table)
        query = build_inventory_query(source_table)

        while True:
            with engine.connect() as connection:
                result = connection.execution_options(stream_results=True).execute(
                    query,
                    {
                        "last_updated_at": checkpoint.updated_at,
                        "last_row_id": checkpoint.row_id,
                        "batch_size": settings.extract_batch_size,
                    },
                )
                records = [dict(row) for row in result.mappings().all()]

            if not records:
                break

            write_records(output_file, records)
            last_record = records[-1]
            checkpoint = Checkpoint(
                updated_at=_normalise_timestamp(last_record["updated_at"]),
                row_id=int(last_record["id"]),
            )
            save_checkpoint(settings.extract_state_path, checkpoint)
            records_written += len(records)
            logger.info(
                "extraction_batch_completed",
                batch_records=len(records),
                total_records=records_written,
                last_row_id=checkpoint.row_id,
            )
    finally:
        engine.dispose()

    return ExtractionResult(
        records_written=records_written,
        output_file=output_file,
        checkpoint=checkpoint,
    )


def main() -> None:
    """Run the inventory extractor as a container or Kubernetes Job entrypoint."""
    settings = get_settings()
    configure_logging(
        log_level=settings.log_level,
        service_name=settings.service_name,
        environment=settings.environment,
    )
    result = run_inventory_extraction(settings)
    logger.info(
        "extraction_completed",
        records_written=result.records_written,
        output_file=str(result.output_file),
        checkpoint_updated_at=result.checkpoint.updated_at.isoformat(),
        checkpoint_row_id=result.checkpoint.row_id,
    )


if __name__ == "__main__":
    main()
