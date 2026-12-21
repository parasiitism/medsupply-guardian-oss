# MedSupply Guardian

An open-source Python foundation for extracting supply data from a SQL database.
The included demo reads a synthetic PostgreSQL `inventory` table incrementally,
writes newline-delimited JSON (NDJSON), and persists a checkpoint so a later run
does not re-export the same records.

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
