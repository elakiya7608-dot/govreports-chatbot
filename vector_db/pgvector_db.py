import psycopg2

def get_connection():
    return psycopg2.connect(
        host="localhost",
        database="Govreports_ai",
        user="postgres",
        password="img@123"
    )