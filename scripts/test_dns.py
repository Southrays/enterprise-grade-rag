import socket
import time

from sqlalchemy.engine import make_url

from app.config import settings

url = make_url(settings.supabase_db_url.get_secret_value())

hostname = url.host
port = url.port or 5432

for attempt in range(1, 21):
    try:
        socket.getaddrinfo(
            hostname,
            port,
            type=socket.SOCK_STREAM,
        )

        print(f"Attempt {attempt}: SUCCESS")

    except socket.gaierror as error:
        print(f"Attempt {attempt}: FAILED - {error}")

    time.sleep(2)