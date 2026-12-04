import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


load_dotenv()

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME"),
)

engine = create_engine(connection_url)

try:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    current_database() AS banco,
                    current_user AS usuario;
            """)
        ).one()

    print("Conexão realizada com sucesso!")
    print(f"Banco: {result.banco}")
    print(f"Usuário: {result.usuario}")

except Exception as error:
    print("Erro ao conectar com o PostgreSQL:")
    print(error)