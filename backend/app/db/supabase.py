import os
from supabase import create_client, Client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://xyzcompany.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "public-anon-key")

def get_supabase() -> Client:
    """
    Initializes and returns a Supabase client.
    In a real application, ensure the environment variables are correctly set.
    """
    return create_client(SUPABASE_URL, SUPABASE_KEY)
