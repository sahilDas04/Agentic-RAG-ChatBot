from getpass import getpass
from pathlib import Path

from sqlalchemy.engine import make_url

from app.config import settings


url = make_url(
    settings.SUPABASE_DATABASE_URL.get_secret_value()
)

password = getpass("Enter your verified database password: ")

url = url.set(
    drivername="postgresql+psycopg",
    password=password,
)

url = url.update_query_dict({
    "sslmode": "require"
})

connection_string = url.render_as_string(
    hide_password=False
)

env_path = Path(".env")

lines = env_path.read_text(
    encoding="utf-8"
).splitlines()

lines = [
    line for line in lines
    if not line.strip().startswith(
        "SUPABASE_DATABASE_URL="
    )
]

lines.append(
    f"SUPABASE_DATABASE_URL={connection_string}"
)

env_path.write_text(
    "\n".join(lines) + "\n",
    encoding="utf-8"
)

print("Supabase configuration updated successfully.")
print("Driver: postgresql+psycopg")
print("SSL: require")
print("Password: [PROTECTED]")