# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.

import logging
import os
import sys
from celery.schedules import crontab
from flask_caching.backends.filesystemcache import FileSystemCache
import pymysql

pymysql.install_as_MySQLdb()

print("🚀 Loading simplified superset_config.py")

# Database configuration
DATABASE_DIALECT = os.getenv("DATABASE_DIALECT")
DATABASE_USER = os.getenv("DATABASE_USER") 
DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD")
DATABASE_HOST = os.getenv("DATABASE_HOST")
DATABASE_PORT = os.getenv("DATABASE_PORT")
DATABASE_DB = os.getenv("DATABASE_DB")

EXAMPLES_USER = os.getenv("EXAMPLES_USER")
EXAMPLES_PASSWORD = os.getenv("EXAMPLES_PASSWORD")
EXAMPLES_HOST = os.getenv("EXAMPLES_HOST")
EXAMPLES_PORT = os.getenv("EXAMPLES_PORT")
EXAMPLES_DB = os.getenv("EXAMPLES_DB")

SQLALCHEMY_DATABASE_URI = (
    f"{DATABASE_DIALECT}://"
    f"{DATABASE_USER}:{DATABASE_PASSWORD}@"
    f"{DATABASE_HOST}:{DATABASE_PORT}/{DATABASE_DB}"
)

SQLALCHEMY_EXAMPLES_URI = os.getenv(
    "SUPERSET__SQLALCHEMY_EXAMPLES_URI",
    (
        f"{DATABASE_DIALECT}://"
        f"{EXAMPLES_USER}:{EXAMPLES_PASSWORD}@"
        f"{EXAMPLES_HOST}:{EXAMPLES_PORT}/{EXAMPLES_DB}"
    ),
)

# Redis configuration
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_CELERY_DB = os.getenv("REDIS_CELERY_DB", "0")
REDIS_RESULTS_DB = os.getenv("REDIS_RESULTS_DB", "1")

RESULTS_BACKEND = FileSystemCache("/app/superset_home/sqllab")

CACHE_CONFIG = {
    "CACHE_TYPE": "RedisCache",
    "CACHE_DEFAULT_TIMEOUT": 300,
    "CACHE_KEY_PREFIX": "superset_",
    "CACHE_REDIS_HOST": REDIS_HOST,
    "CACHE_REDIS_PORT": REDIS_PORT,
    "CACHE_REDIS_DB": REDIS_RESULTS_DB,
}
DATA_CACHE_CONFIG = CACHE_CONFIG
THUMBNAIL_CACHE_CONFIG = CACHE_CONFIG

# Celery configuration
class CeleryConfig:
    broker_url = f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_CELERY_DB}"
    imports = (
        "superset.sql_lab",
        "superset.tasks.scheduler", 
        "superset.tasks.thumbnails",
        "superset.tasks.cache",
    )
    result_backend = f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_RESULTS_DB}"
    worker_prefetch_multiplier = 1
    task_acks_late = False
    beat_schedule = {
        "reports.scheduler": {
            "task": "reports.scheduler",
            "schedule": crontab(minute="*", hour="*"),
        },
        "reports.prune_log": {
            "task": "reports.prune_log",
            "schedule": crontab(minute=10, hour=0),
        },
    }

CELERY_CONFIG = CeleryConfig

# CRITICAL: Enable embedding features
FEATURE_FLAGS = {
    "ALERT_REPORTS": True,
    "EMBEDDED_SUPERSET": True,
    "DASHBOARD_NATIVE_FILTERS": True,
    "ENABLE_TEMPLATE_PROCESSING": True,
}

# CRITICAL: Guest token configuration - USE ONE SECRET ONLY
GUEST_TOKEN_JWT_SECRET = "test-secret-123"  # Same secret for everything
GUEST_TOKEN_JWT_ALGO = "HS256"
GUEST_ROLE_NAME = "Admin"  # Use Public, not Admin

# CRITICAL: Disable security restrictions for development
TALISMAN_ENABLED = False
WTF_CSRF_ENABLED = False

# CRITICAL: Enable CORS for your React app
ENABLE_CORS = True
CORS_OPTIONS = {
    'supports_credentials': True,
    'allow_headers': ['*'],
    'resources': ['*'],
    'origins': [
        'http://localhost:5173',
        'http://localhost:3000',
        'http://localhost:8080'
    ]
}

# Allow iframe embedding
HTTP_HEADERS = {
    'X-Frame-Options': 'ALLOWALL'
}

# Other settings
ALERT_REPORTS_NOTIFICATION_DRY_RUN = True
WEBDRIVER_BASEURL = f"http://superset_app{os.environ.get('SUPERSET_APP_ROOT', '/')}/"
WEBDRIVER_BASEURL_USER_FRIENDLY = f"http://localhost:8888/{os.environ.get('SUPERSET_APP_ROOT', '/')}/"
SQLLAB_CTAS_NO_LIMIT = True

# Logging
log_level_text = os.getenv("SUPERSET_LOG_LEVEL", "INFO")
LOG_LEVEL = getattr(logging, log_level_text.upper(), logging.INFO)

print("✅ Simplified superset_config.py loaded")
print(f"✅ EMBEDDED_SUPERSET: {FEATURE_FLAGS.get('EMBEDDED_SUPERSET')}")
print(f"✅ GUEST_TOKEN_JWT_SECRET: {'Set' if GUEST_TOKEN_JWT_SECRET else 'Not Set'}")
print(f"✅ GUEST_ROLE_NAME: {GUEST_ROLE_NAME}")
print(f"✅ WTF_CSRF_ENABLED: {WTF_CSRF_ENABLED}")

# Import Docker config if available
try:
    import superset_config_docker  
    from superset_config_docker import *  # noqa: F403
    logging.getLogger(__name__).info(f"Loaded Docker configuration at [{superset_config_docker.__file__}]")
except ImportError:
    logging.getLogger(__name__).info("Using default Docker config...")

if os.getenv("CYPRESS_CONFIG") == "true":
    base_dir = os.path.dirname(__file__)
    module_folder = os.path.abspath(os.path.join(base_dir, "../../tests/integration_tests/"))
    sys.path.insert(0, module_folder)
    from superset_test_config import *  # noqa
    sys.path.pop(0)