"""Focused checks for local Airflow secret initialization."""

from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path

from init_airflow_secrets import initialize


class InitializeAirflowSecretsTest(unittest.TestCase):
    def test_creates_valid_files_and_preserves_them_on_rerun(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(dir=repo, prefix=".airflow-secret-test-") as temporary_directory:
            directory = Path(temporary_directory)
            created = initialize(directory)
            self.assertEqual(
                set(created),
                {
                    "airflow_metadata_password",
                    "airflow_fernet_key",
                    "airflow_api_secret",
                    "airflow_jwt_secret",
                },
            )
            before = {path.name: path.read_bytes() for path in directory.iterdir()}
            key = base64.urlsafe_b64decode(before["airflow_fernet_key"].strip())
            self.assertEqual(len(key), 32)
            self.assertEqual(initialize(directory), [])
            self.assertEqual(before, {path.name: path.read_bytes() for path in directory.iterdir()})


if __name__ == "__main__":
    unittest.main()
