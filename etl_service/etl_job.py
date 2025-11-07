import os
import pandas as pd
import boto3
from sqlalchemy import create_engine, text
import logging
from prometheus_client import start_http_server, Counter
import threading
import time

# ------------------------------
# Logging
# ------------------------------
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ------------------------------
# Environment variables
# ------------------------------
DB_URL = os.getenv("DATABASE_URL")
RAW_BUCKET = os.getenv("MINIO_BUCKET_RAW")
PROCESSED_BUCKET = os.getenv("MINIO_BUCKET_PROCESSED")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
SECRET_KEY = os.getenv("MINIO_SECRET_KEY")

# ------------------------------
# S3 / MinIO client
# ------------------------------
s3 = boto3.client(
    's3',
    endpoint_url=MINIO_ENDPOINT,
    aws_access_key_id=ACCESS_KEY,
    aws_secret_access_key=SECRET_KEY
)

# ------------------------------
# Database engine
# ------------------------------
engine = create_engine(DB_URL)

# ------------------------------
# Prometheus metrics
# ------------------------------
processed_files_counter = Counter('etl_processed_files_total', 'Total number of files successfully processed')
failed_files_counter = Counter('etl_failed_files_total', 'Total number of files failed during processing')

def start_metrics_server(port=8000):
    """Start Prometheus metrics HTTP server."""
    start_http_server(port)
    logging.info(f"Prometheus metrics server started on port {port}")

# Start metrics server in a separate thread
metrics_thread = threading.Thread(target=start_metrics_server, daemon=True)
metrics_thread.start()

# ------------------------------
# ETL logic
# ------------------------------
def run_etl_once():
    """Run ETL job once."""
    try:
        with engine.connect() as conn:
            files = conn.execute(text("SELECT file_name FROM ingests WHERE status='uploaded'")).fetchall()
            if not files:
                logging.info("No files to process.")
                return

            for (filename,) in files:
                try:
                    logging.info(f"Processing {filename}")
                    s3.download_file(RAW_BUCKET, filename, filename)

                    # Read CSV and process
                    df = pd.read_csv(filename, sep=';')
                    # Aggregate example: count per cardio value
                    agg = df.groupby("cardio").size().reset_index(name="count")

                    outname = f"processed_{filename}"
                    agg.to_csv(outname, index=False)
                    s3.upload_file(outname, PROCESSED_BUCKET, outname)

                    os.remove(filename)
                    os.remove(outname)

                    conn.execute(text("UPDATE ingests SET status='processed' WHERE file_name=:n"), {"n": filename})
                    conn.commit()
                    logging.info(f"Processed and saved {outname}")
                    processed_files_counter.inc()  # increment Prometheus counter

                except Exception as e_file:
                    logging.error(f"Failed processing {filename}: {e_file}")
                    failed_files_counter.inc()  # increment failed counter

    except Exception as e_db:
        logging.error(f"ETL job failed: {e_db}")

# ------------------------------
# Main loop for continuous running
# ------------------------------
if __name__ == "__main__":
    logging.info("ETL service started, running in continuous mode...")
    while True:
        run_etl_once()
        time.sleep(30)  # wait 30 seconds before checking again
