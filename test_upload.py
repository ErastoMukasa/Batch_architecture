import os
import requests
import boto3
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# -------------------------------
# Load .env file
# -------------------------------
load_dotenv(dotenv_path=r"C:\laragon\www\Batch_architecture\.env")

# -------------------------------
# Configuration
# -------------------------------
UPLOAD_URL = "http://localhost:5000/upload"
CSV_FILE_PATH = r"C:\laragon\www\Batch_architecture\storage\data\raw\cardio_train.csv"

# MinIO configuration
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "raw-data")

# Postgres configuration
PG_HOST = os.getenv("POSTGRES_HOST", "localhost")
PG_PORT = int(os.getenv("POSTGRES_PORT", 5432))
PG_DB = os.getenv("POSTGRES_DB")
PG_USER = os.getenv("POSTGRES_USER")
PG_PASSWORD = os.getenv("POSTGRES_PASSWORD")

# -------------------------------
# Step 0: Check file exists
# -------------------------------
if not os.path.exists(CSV_FILE_PATH):
    print(f"Error: File does not exist at {CSV_FILE_PATH}")
    exit(1)

# -------------------------------
# Step 1: Upload file via ingestion service
# -------------------------------
with open(CSV_FILE_PATH, "rb") as f:
    files = {"file": f}
    try:
        response = requests.post(UPLOAD_URL, files=files)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Error uploading file: {e}")
        exit(1)

print("✅ File uploaded successfully via ingestion service")
print("Response:", response.json())

# -------------------------------
# Step 2: Verify file in MinIO
# -------------------------------
s3 = boto3.client(
    "s3",
    endpoint_url=MINIO_ENDPOINT,
    aws_access_key_id=MINIO_ACCESS_KEY,
    aws_secret_access_key=MINIO_SECRET_KEY,
)

objects = s3.list_objects_v2(Bucket=MINIO_BUCKET)
file_names = [obj['Key'] for obj in objects.get('Contents', [])]

if os.path.basename(CSV_FILE_PATH) in file_names:
    print(f"✅ File found in MinIO bucket '{MINIO_BUCKET}'")
else:
    print(f"❌ File NOT found in MinIO bucket '{MINIO_BUCKET}'")

# -------------------------------
# Step 3: Verify record in Postgres
# -------------------------------
try:
    conn = psycopg2.connect(
        host=PG_HOST,
        port=PG_PORT,
        database=PG_DB,
        user=PG_USER,
        password=PG_PASSWORD
    )
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute(
        "SELECT * FROM ingests WHERE file_name=%s ORDER BY uploaded_at DESC LIMIT 1",
        (os.path.basename(CSV_FILE_PATH),)
    )
    record = cursor.fetchone()
    if record:
        print(f"✅ Record found in Postgres: {record}")
    else:
        print("❌ No record found in Postgres for uploaded file")
    cursor.close()
    conn.close()
except Exception as e:
    print(f"Error connecting to Postgres: {e}")
