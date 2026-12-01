import os
import psycopg
from pgvector.psycopg import register_vector
from dotenv import load_dotenv

load_dotenv()

def get_conn():
    conn = psycopg.connect(os.environ["DATABASE_URL"], prepare_threshold=None)
    register_vector(conn)          # lets Python send/receive vectors
    return conn