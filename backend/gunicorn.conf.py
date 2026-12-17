# Gunicorn production config for CareerBridge
import os

# Room membership is process-local. Serve concurrent sockets with threads.
workers = 1
worker_class = "gthread"
threads = 64

# Bind to 0.0.0.0 so Docker/Render can expose it
bind = f"0.0.0.0:{os.environ.get('PORT', '5000')}"

# Timeouts — increase for slow cold starts on Render free tier
timeout = 120
keepalive = 5

# Logging
accesslog = "-"   # stdout
errorlog = "-"    # stderr
loglevel = os.environ.get("LOG_LEVEL", "info")
