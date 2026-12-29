# MedSupply Guardian

An open-source Python foundation for extracting supply data from a SQL database.
The included demo reads a synthetic PostgreSQL `inventory` table incrementally,
writes newline-delimited JSON (NDJSON), and persists a checkpoint so a later run
does not re-export the same records.

## Portfolio demo: inventory and AI

The FastAPI application creates and reads inventory, updates quantities and per-item
low-stock thresholds, lists low-stock items, and explains one stock result using a
local Ollama model. This is a local prototype using synthetic data, not a deployed
multi-user product. The model explains a rule-based result; it can make mistakes.

```mermaid
flowchart LR
    User[FastAPI docs] --> API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> Graph[LangGraph stock rule]
    Graph --> Model[Local Ollama explanation]
```

Start Docker Desktop and run `docker compose up -d postgres`. A fresh database
includes the threshold column. For an existing database created before this change,
apply the non-destructive migration once from PowerShell:

```powershell
Get-Content .\scripts\001_add_inventory_low_stock_threshold.sql -Raw | docker compose exec -T postgres psql -U medsupply -d medsupply -v ON_ERROR_STOP=1
$env:MSG_SOURCE_DATABASE_URL = "postgresql+psycopg://medsupply:medsupply@localhost:54329/medsupply"
uv run uvicorn medsupply_guardian.main:app
```

Open http://127.0.0.1:8000/docs. Create a synthetic item using POST /api/v1/inventory,
set its threshold with PATCH /api/v1/inventory/{item_id}/threshold, and view
GET /api/v1/inventory/low-stock. With no query parameter, the list compares each
quantity with its saved threshold. An optional `threshold` parameter overrides
all saved values for that request. Results are limited to 100 items.

For AI analysis, run Ollama with the `qwen2.5:1.5b` model and call
POST /api/v1/inventory/{item_id}/stock-analysis. This endpoint currently uses its
own request threshold, defaulting to 50; it does not read the item's saved threshold.
Run automated tests with `uv run pytest`. Tests mock the model and use SQLite;
they do not replace a live PostgreSQL and Ollama demonstration.

## Current LangGraph workflows

The project currently contains two separate workflows. Both take synthetic
`quantity` and `threshold` values as input; neither reads from the database or
changes inventory.

### Rule-based workflow

```mermaid
flowchart LR
    S([START]) --> A[check_stock: compare quantity and threshold]
    A --> B[create_message: generate a fixed explanation]
    B --> E([END])
```

The `check_stock` node uses Python rules. This workflow does not call an AI model.

### AI explanation workflow

```mermaid
flowchart LR
    S([START]) --> A[check_stock: apply the same Python rule]
    A --> B[create_ai_message: request an explanation]
    B --> E([END])
    B -. model call .-> O[Local Ollama: qwen2.5:1.5b]
    O -. model response .-> B
```

The Python rule determines the stock status; the local model explains the
provided facts. Model output may be incorrect and requires human review. This is
an AI-assisted workflow, not yet a multi-agent system or a medical decision tool.

To try it locally, install and run Ollama, download `qwen2.5:1.5b`, and run:

```powershell
uv run python scripts/run_ai_stock_workflow.py
```

Use synthetic data for this demo. Tests mock the model; they do not require a
running Ollama service.

## Local Docker demo

Prerequisites: Docker Desktop or another Docker Compose-compatible container engine.

Start the synthetic PostgreSQL source database:

```powershell
docker compose up -d postgres
```

Run the extractor once:

```powershell
docker compose run --rm extractor
```

Inspect the generated records and checkpoint:

```powershell
Get-Content .\local-data\extracts\*.ndjson
Get-Content .\local-data\state\inventory-checkpoint.json
```

Run the extractor again. It should log `records_written: 0`, demonstrating that
the checkpoint skips already exported records after a successful run. A failure
after writing a batch but before saving its checkpoint can produce duplicates on
retry; this demo does not provide exactly-once delivery. Source updates with
backdated timestamps and deleted rows may also be missed. To reset the demo database
and local output, stop it with `docker compose down -v` and remove `local-data`.

## Run without Docker

Set a database URL for a PostgreSQL, MySQL/MariaDB, SQL Server, or SQLite source,
then run the job. The bundled PostgreSQL driver is `psycopg`; install the relevant
SQLAlchemy driver for another database engine.

```powershell
uv sync
$env:MSG_SOURCE_DATABASE_URL = "postgresql+psycopg://readonly-user:password@localhost:5432/source_db"
$env:MSG_EXTRACT_OUTPUT_DIR = "local-data/extracts"
$env:MSG_EXTRACT_STATE_PATH = "local-data/state/inventory-checkpoint.json"
uv run python -m medsupply_guardian.jobs.extract_inventory
```

The source table must contain `id`, `item_code`, `quantity`, and `updated_at`
columns. The extractor reads it in `updated_at, id` order and writes its
checkpoint only after a batch is written successfully.

## Kubernetes CronJob

Build and push the image to a registry you control, replace the example image in
`k8s/cronjob.yaml`, and provision a PersistentVolumeClaim using your cluster's
storage class. Configure a real secret using `k8s/secret.example.yaml` as a
reference. The volume must be writable by the container's group (10001).

```powershell
kubectl apply -f .\k8s\cronjob.yaml
kubectl apply -f .\k8s\pvc.example.yaml
# Create the source-database Secret securely before starting the job.
kubectl -n medsupply create job --from=cronjob/medsupply-inventory-extractor extractor-smoke-test
kubectl -n medsupply logs job/extractor-smoke-test
```

The CronJob runs every six hours in UTC, forbids overlapping runs, and retries a
failed Job twice. Use a read-only database account, TLS, a real secret manager,
and persistent storage for the output and checkpoint in production.
