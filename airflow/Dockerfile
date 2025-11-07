# Use official Airflow image
FROM apache/airflow:2.7.1

# Switch to airflow user to install packages
USER airflow

# Install required Python packages
RUN pip install --user boto3 pandas psycopg2-binary

# Copy DAGs
COPY dags/ /opt/airflow/dags/

# Set airflow user as default
USER airflow
