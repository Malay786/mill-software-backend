import multiprocessing

# Server socket
bind = '127.0.0.1:8000'
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'sync'
worker_connections = 1000
timeout = 120
keepalive = 2

# Logging
accesslog = '/home/ubuntu/mill-software-backend/logs/gunicorn-access.log'
errorlog = '/home/ubuntu/mill-software-backend/logs/gunicorn-error.log'
loglevel = 'info'
access_log_format = '%%(h)s %%(l)s %%(u)s %%(t)s "%%(r)s" %%(s)s %%(b)s "%%(f)s" "%%(a)s"'

# Process naming
proc_name = 'mill-software-backend'

# Server mechanics
daemon = False
pidfile = '/home/ubuntu/mill-software-backend/gunicorn.pid'
user = None
group = None
tmp_upload_dir = None

# SSL
keyfile = ''
certfile = ''
