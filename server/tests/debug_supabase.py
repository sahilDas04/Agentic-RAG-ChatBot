from getpass import getpass

import psycopg
from sqlalchemy.engine import make_url

from app.config import settings


url = make_url(
    settings.SUPABASE_DATABASE_URL.get_secret_value()
)

password = getpass("Enter your Supabase database password: ")

try:
    with psycopg.connect(
        host=url.host,
        port=url.port or 5432,
        dbname="postgres",
        user=url.username,
        password=password,
        sslmode="require",
        connect_timeout=15,
    ) as connection:

        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

            print("Database connection successful!")
            print("Result:", cursor.fetchone())

except psycopg.OperationalError as error:
    print("Connection failed:")
    print(str(error).replace(password, "[REDACTED]")
          if password else str(error))