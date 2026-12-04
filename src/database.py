import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


def get_engine():
    database_config = {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "database": os.getenv("DB_NAME"),
        "username": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
    }

    missing_values = [
        key
        for key, value in database_config.items()
        if not value
    ]

    if missing_values:
        raise ValueError(
            "Configurações ausentes no .env: "
            + ", ".join(missing_values)
        )

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=database_config["username"],
        password=database_config["password"],
        host=database_config["host"],
        port=int(database_config["port"]),
        database=database_config["database"],
    )

    return create_engine(
        connection_url,
        pool_pre_ping=True,
    )