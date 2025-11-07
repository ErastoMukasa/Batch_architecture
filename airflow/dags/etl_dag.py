from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import os

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2025, 11, 1),
    'retries': 2,
    'retry_delay': timedelta(minutes=1),
}

# Environment variables for the ETL job
etl_env = {
    'DATABASE_URL': os.getenv('DATABASE_URL', 'postgresql+psycopg2://user:password@postgres:5432/metadata'),
    'MINIO_ENDPOINT': os.getenv('MINIO_ENDPOINT', 'http://minio:9000'),
    'MINIO_ACCESS_KEY': os.getenv('MINIO_ACCESS_KEY', 'admin'),
    'MINIO_SECRET_KEY': os.getenv('MINIO_SECRET_KEY', 'password123'),
    'MINIO_BUCKET_RAW': os.getenv('MINIO_BUCKET_RAW', 'raw-data'),
    'MINIO_BUCKET_PROCESSED': os.getenv('MINIO_BUCKET_PROCESSED', 'processed-data'),
}

with DAG(
    'etl_dag',
    default_args=default_args,
    schedule_interval='@daily',
    catchup=False,
    tags=['ETL', 'MinIO', 'Postgres']
) as dag:

    run_etl = BashOperator(
        task_id='run_etl',
        bash_command="docker exec etl_service python /app/etl_job.py",
        env=etl_env,
        retries=2,
        retry_delay=timedelta(minutes=1)
    )

    run_etl
