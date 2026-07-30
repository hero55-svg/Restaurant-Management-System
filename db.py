# db.py
import os
from dotenv import load_dotenv, find_dotenv
import mysql.connector

# Load .env if it exists locally. In production (Render), env vars are
# injected by the platform directly — no .env file is needed or present.
dotenv_path = find_dotenv()
if dotenv_path:
    load_dotenv(dotenv_path)

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 3306))

if not DB_USER or not DB_NAME:
    raise RuntimeError("Missing DB_USER or DB_NAME. Set them in .env (local) or Render environment variables (production).")


def get_connection():
    """
    Return a new mysql.connector connection.
    Caller must close the connection when finished.
    """
    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        autocommit=False
    )
