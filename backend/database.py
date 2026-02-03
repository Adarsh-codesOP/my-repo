import os
from supabase import create_client, Client

# These will be set in Render environment
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    # Fallback/Warning for local dev if not set
    print("Warning: SUPABASE_URL or SUPABASE_KEY not set.")
    # In production, this might raise an error
    
def get_supabase() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)
