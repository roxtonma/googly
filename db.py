"""
Supabase client singleton.
Relies on SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY being set in the environment
(loaded by server.py / seed.py before this module is used).
"""

import os
from supabase import create_client, Client

_client: Client | None = None


def get_db() -> Client:
    global _client
    if _client is None:
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if not url or not key:
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in the environment. "
                "Add them to googly/.env"
            )
        _client = create_client(url, key)
    return _client
