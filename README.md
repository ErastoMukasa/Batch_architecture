# 🧠 Batch Architecture — Microservice-Based Data Processing System

**Master’s Project | Data Engineering and Microservices Architecture**  
**Author:** Erasto Mukasa  
**Repository:** [Batch_architecture](https://github.com/ErastoMukasa/Batch_architecture)

---

## Overview

This project implements a **modular batch data processing architecture** using **Dockerized microservices**.  
The system enables ingestion, transformation, and monitoring of data in a local environment:

- **Flask APIs** for ingestion and ETL
- **PostgreSQL** for metadata
- **MinIO** for object storage
- **Apache Airflow** for orchestration
- **Prometheus** & **Grafana** for observability

> All services are containerized for local development and simulate production-grade workflows.

---

## System Architecture

### Components

| Service               | Role                                  | Port(s)      | Technology         |
|-----------------------|--------------------------------------|-------------|------------------|
| PostgreSQL            | Metadata database                     | 5432        | PostgreSQL 15     |
| MinIO                 | Object storage for raw & processed   | 9000, 9001  | MinIO             |
| Ingestion Service     | Upload CSVs to MinIO & log metadata  | 5000        | Flask, SQLAlchemy, boto3 |
| ETL Service           | Process & transform files            | 8000        | Python, Pandas, boto3    |
| Airflow               | Orchestrates ETL workflow            | 8081        | Apache Airflow    |
| Prometheus            | Collects metrics from services       | 9090        | Prometheus        |
| Grafana               | Visualizes metrics & dashboards     | 3000        | Grafana           |

---

### Architecture Diagram



---
    +---------------------+
    |     User Upload     |
    +----------+----------+
               |
               v
    +----------+----------+
    |   Ingestion Service |
    | (MinIO + Postgres) |
    +----------+----------+
               |
               v
    +----------+----------+
    |     MinIO Storage   |
    |   (raw-data bucket) |
    +----------+----------+
               |
               v
    +----------+----------+
    |   ETL Service       |
    | (process & upload   |
    |  processed files)   |
    +----------+----------+
               |
               v
    +----------+----------+
    | Airflow Orchestration|
    +----------+----------+
               |
               v
    +---------------------+
    | Monitoring Stack    |
    | (Prometheus + Grafana) |
    +---------------------+

---

## Deployment Instructions

### 1. Clone the repository

```bash
git clone https://github.com/ErastoMukasa/Batch_architecture.git
cd Batch_architecture
2. Start all services
bash
Copy code
docker-compose up --build
3. Access the system
Service	URL
MinIO Console	http://localhost:9001
Ingestion Service	http://localhost:5000
Airflow Web UI	http://localhost:8081
Prometheus	http://localhost:9090
Grafana	http://localhost:3000
PostgreSQL	localhost:5432

Microservices Description
Ingestion Service
Uploads CSV files to MinIO (raw-data bucket)

Logs metadata in PostgreSQL

Exposes Prometheus metrics at /metrics

Environment Variables

bash
Copy code
DATABASE_URL=postgresql+psycopg2://user:password@postgres:5432/metadata
MINIO_ENDPOINT=http://minio:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=password123
MINIO_BUCKET=raw-data
ETL Service
Processes uploaded data and stores results in processed-data bucket

Aggregates CSV data (example: group by cardio)

Updates metadata table in PostgreSQL

Exposes Prometheus metrics (/metrics) on port 8000

Prometheus Counters

python
Copy code
etl_processed_files_total  # total successfully processed files
etl_failed_files_total     # total failed processing attempts
Airflow Orchestration
DAG file: etl_dag.py manages ETL execution

Retries tasks on failure

Tracks dependencies

Access Web UI

text
Copy code
http://localhost:8081
Monitoring & Observability
Prometheus (monitoring/prometheus.yml)
yaml
Copy code
global:
  scrape_interval: 10s

scrape_configs:
  - job_name: 'ingestion_service'
    static_configs:
      - targets: ['ingestion_service:5000']

  - job_name: 'etl_service'
    static_configs:
      - targets: ['etl_service:8000']

  - job_name: 'airflow'
    static_configs:
      - targets: ['airflow:8080']
Grafana Dashboards
Metrics displayed:

ingestion_uploaded_files

etl_processed_files_total

etl_failed_files_total

Access UI: http://localhost:3000

Data Flow Summary
Ingestion: User uploads CSV → MinIO → PostgreSQL metadata

Transformation: ETL Service downloads → aggregates → uploads processed data

Orchestration: Airflow DAG triggers ETL automatically

Monitoring: Prometheus scrapes metrics → Grafana visualizes dashboards

Reliability & Security
Services isolated using Docker networks

Auto-restart on failure

Environment variables for credentials

Metrics collection via Prometheus

Version-controlled code for reproducibility

Repository Structure
Copy code
Batch_architecture/
├── ingestion_service/
│   ├── app.py
│   ├── Dockerfile
├── etl_service/
│   ├── etl_job.py
│   ├── Dockerfile
├── airflow/
│   ├── dags/
│   │   └── etl_dag.py
├── monitoring/
│   └── prometheus.yml
├── docker-compose.yml
└── README.md
Lessons Learned
Containerized microservices using Docker Compose

ETL orchestration with Airflow DAGs

Observability with Prometheus & Grafana

End-to-end reproducible batch processing workflow

Future Improvements
Add Prometheus alerts & rules

Introduce data validation & schema checks

Centralized API Gateway

Cloud deployment (AWS, GCP, Azure)

License
This project is for academic and demonstration purposes only.

Acknowledgements
Apache Airflow

Prometheus

Grafana Labs

MinIO

Docker
