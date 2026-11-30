"""Print the local Airflow metadata URI without storing its password in Compose."""

from pathlib import Path
from urllib.parse import quote_plus


password = Path("/run/secrets/airflow_metadata_password").read_text(encoding="utf-8").strip()
print(f"postgresql+psycopg2://airflow:{quote_plus(password)}@airflow-metadata:5432/airflow", end="")
