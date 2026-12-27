from sqlalchemy.engine import make_url

from app.config import settings

url = make_url(settings.supabase_db_url.get_secret_value())

print("Database host:", url.host)
print("Database port:", url.port)
print("Database name:", url.database)
print("Database username:", url.username)