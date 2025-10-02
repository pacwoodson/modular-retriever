from supabase import create_client, Client, ClientOptions
import os
from dotenv import load_dotenv
load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")

def get_supabase() -> Client:
    return create_client(
        url,
        key,
        ClientOptions(
            storage_client_timeout=60000,
        )
    )