# Generic ETL Pipeline Project

A robust, generalized Data Engineering pipeline capable of ingesting data from multiple sources (Files, APIs, DBs), validating structure and quality, handling errors and recovery, and providing observability through logging and a web dashboard.

## Features Built
- Ingestion (File-based, extensible to API/DB)
- Validation (Schema and Data Quality checks)
- Monitoring (Status tracking, SLA detection)
- Recovery (Dead Letter Queue, Retries)
- Security (Role-based access control placeholders)
- Orchestration via `main_pipeline.py`

## Quick Start
1. Install dependencies: `pip install -r requirements.txt`
2. Place data (e.g., `covid-19_case_data.csv`) into the `data/` folder.
3. Run pipeline: `python main_pipeline.py --file covid-19_case_data.csv`
4. Start dashboard: `python dashboard/app.py`
