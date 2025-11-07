import os
import time
from flask import Flask, request, jsonify, Response
from werkzeug.utils import secure_filename
import boto3
from sqlalchemy import create_engine, text

app = Flask(__name__)

# -------------------- Environment Setup --------------------
DB_URL = os.getenv("DATABASE_URL")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
SECRET_KEY = os.getenv("MINIO_SECRET_KEY")
BUCKET = os.getenv("MINIO_BUCKET", "raw-data")

# -------------------- Database Initialization --------------------
engine = create_engine(DB_URL)

def wait_for_db(engine, retries=10, delay=3):
    for i in range(retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("✅ Database connection established")
            return True
        except Exception as e:
            print(f"⏳ Waiting for database ({i+1}/{retries})... Error: {e}")
            time.sleep(delay)
    raise Exception("❌ Database not reachable after several attempts.")

def init_db(engine):
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS ingests (
                id SERIAL PRIMARY KEY,
                file_name TEXT NOT NULL,
                status TEXT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        conn.commit()
        print("✅ Table 'ingests' verified/created successfully")

def setup_database():
    wait_for_db(engine)
    init_db(engine)

setup_database()

# -------------------- MinIO Client Setup --------------------
s3 = boto3.client(
    's3',
    endpoint_url=MINIO_ENDPOINT,
    aws_access_key_id=ACCESS_KEY,
    aws_secret_access_key=SECRET_KEY,
)

# -------------------- Routes --------------------
@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    f = request.files["file"]
    filename = secure_filename(f.filename)
    f.save(filename)

    try:
        # Upload to MinIO
        s3.upload_file(filename, BUCKET, filename)
        os.remove(filename)

        # Record upload in Postgres
        with engine.connect() as conn:
            conn.execute(
                text("INSERT INTO ingests (file_name, status) VALUES (:n, 'uploaded')"),
                {"n": filename}
            )
            conn.commit()

        return jsonify({"message": f"{filename} uploaded successfully"}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

@app.route("/metrics", methods=["GET"])
def metrics():
    """Expose basic ingestion stats for Prometheus."""
    with engine.connect() as conn:
        uploaded = conn.execute(text("SELECT COUNT(*) FROM ingests WHERE status='uploaded'")).scalar()
        processed = conn.execute(text("SELECT COUNT(*) FROM ingests WHERE status='processed'")).scalar()

    metrics_text = f"""
# HELP ingestion_uploaded_files Total number of files uploaded
# TYPE ingestion_uploaded_files gauge
ingestion_uploaded_files {uploaded}

# HELP ingestion_processed_files Total number of files processed
# TYPE ingestion_processed_files gauge
ingestion_processed_files {processed}
"""
    return Response(metrics_text, mimetype="text/plain")

# -------------------- Run Flask --------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
