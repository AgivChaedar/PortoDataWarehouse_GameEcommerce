"""Create missing local-only secrets required by the Airflow Compose profile."""

from __future__ import annotations

import argparse
import base64
import secrets
from pathlib import Path


def initialize(directory: Path) -> list[str]:
    directory.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []
    values = {
        "airflow_metadata_password": secrets.token_urlsafe(48),
        "airflow_fernet_key": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii"),
        "airflow_api_secret": secrets.token_urlsafe(48),
        "airflow_jwt_secret": secrets.token_urlsafe(48),
    }
    for name, value in values.items():
        path = directory / name
        if not path.exists():
            path.write_text(value, encoding="utf-8")
            try:
                path.chmod(0o600)
            except OSError:
                # Windows ACLs, not POSIX mode bits, control local file access.
                pass
            generated.append(name)
    return generated


def main() -> None:
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, default=repo / ".secrets")
    args = parser.parse_args()
    generated = initialize(args.directory)
    if generated:
        print("Created Airflow secret files: " + ", ".join(generated))
    else:
        print("Airflow secret files already exist; no files were changed.")


if __name__ == "__main__":
    main()
