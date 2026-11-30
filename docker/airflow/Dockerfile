ARG AIRFLOW_VERSION=3.3.2
ARG PYTHON_VERSION=3.12
FROM apache/airflow:${AIRFLOW_VERSION}-python${PYTHON_VERSION}

USER root
RUN python -m venv /opt/dbt-venv && chown -R airflow:root /opt/dbt-venv
USER airflow

COPY --chown=airflow:root dbt/requirements.txt /tmp/dbt-requirements.txt
RUN /opt/dbt-venv/bin/pip install --no-cache-dir -r /tmp/dbt-requirements.txt
COPY --chown=airflow:root docker/airflow/airflow_db_uri.py /opt/airflow/porto-scripts/airflow_db_uri.py
COPY --chown=airflow:root dbt/ /opt/porto/dbt/

ENV PATH="/opt/dbt-venv/bin:${PATH}" \
    DBT_PROJECT_DIR=/opt/porto/dbt
