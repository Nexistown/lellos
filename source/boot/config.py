import os

# --- VIEW ---
CONF_VIEW_PATH = "themes"

# --- SESSION ---
CONF_SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY", "session_secret_key")
CONF_SESSION_COOKIE = "admin_session"
CONF_SESSION_MAX_AGE = 60 * 60 * 8  # 8h

# --- PASSWORD ---
CONF_PASSWD_ROUNDS = 12
