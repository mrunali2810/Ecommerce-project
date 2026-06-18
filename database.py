from supabase import create_client

SUPABASE_URL = "https://hhkctiyaxcqgtxqmlxwy.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imhoa2N0aXlheGNxZ3R4cW1seHd5Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODE2NjI4MzIsImV4cCI6MjA5NzIzODgzMn0.cDu_lBPR0EhRqvcK6fqrWF4GeNcu7dBdgCYrIUQYv5k"

def get_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)