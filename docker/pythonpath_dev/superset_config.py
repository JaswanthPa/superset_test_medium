# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
#
# This file is included in the final Docker image and SHOULD be overridden when
# deploying the image to prod. Settings configured here are intended for use in local
# development environments. Also note that superset_config_docker.py is imported
# as a final step as a means to override "defaults" configured here
#
import logging
import os
import sys
import jwt
from flask import request, g

from celery.schedules import crontab
from flask_caching.backends.filesystemcache import FileSystemCache

import pymysql
pymysql.install_as_MySQLdb()

# Initialize logger FIRST
logger = logging.getLogger(__name__)

# JWT Configuration
JWT_SECRET = 'your-secret-key-change-this'
JWT_ALGORITHM = 'HS256'

def get_jwt_token():
    """Extract JWT token from various sources"""
    print("🔍 FLOW: Starting get_jwt_token()")
    try:
        # Try URL parameter first
        print("🔍 FLOW: Checking URL parameters for token...")
        token = request.args.get('token')
        if token:
            print(f"✅ FLOW: JWT token found in URL parameters (length: {len(token)})")
            logger.debug("JWT token found in URL parameters")
            return token
            
        print("❌ FLOW: No token in URL parameters")
        
        # Try Authorization header
        print("🔍 FLOW: Checking Authorization header...")
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            print(f"✅ FLOW: JWT token found in Authorization header (length: {len(token)})")
            logger.debug("JWT token found in Authorization header")
            return token
            
        print("❌ FLOW: No token in Authorization header")
        
        # Try cookies
        print("🔍 FLOW: Checking cookies for token...")
        token = request.cookies.get('token')
        if token:
            print(f"✅ FLOW: JWT token found in cookies (length: {len(token)})")
            logger.debug("JWT token found in cookies")
            return token
            
        print("❌ FLOW: No token in cookies")
        
        # Try from session/context if available
        print("🔍 FLOW: Checking Flask g context...")
        if hasattr(g, 'jwt_token') and g.jwt_token:
            print(f"✅ FLOW: JWT token found in Flask g context (length: {len(g.jwt_token)})")
            logger.debug("JWT token found in Flask g context")
            return g.jwt_token
            
        print("❌ FLOW: No token in Flask g context")
        print("❌ FLOW: No JWT token found in any source")
        logger.debug("No JWT token found in any source")
        return None
        
    except Exception as e:
        print(f"💥 FLOW ERROR: Error extracting JWT token: {e}")
        logger.error(f"Error extracting JWT token: {e}")
        return None

def decode_jwt_payload():
    """Decode JWT token and return payload"""
    print("🔍 FLOW: Starting decode_jwt_payload()")
    try:
        token = get_jwt_token()
        if not token:
            print("❌ FLOW: No token received from get_jwt_token()")
            return None
            
        print(f"🔍 FLOW: Attempting to decode JWT token (first 20 chars: {token[:20]}...)")
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        print(f"✅ FLOW: JWT successfully decoded!")
        print(f"🔍 FLOW: Payload keys: {list(payload.keys())}")
        print(f"🔍 FLOW: Username in payload: {payload.get('userName', 'NOT_FOUND')}")
        print(f"🔍 FLOW: DistributorId in payload: {payload.get('distributorId', 'NOT_FOUND')}")
        logger.debug(f"JWT payload decoded successfully for user: {payload.get('userName', 'unknown')}")
        return payload
        
    except jwt.ExpiredSignatureError:
        print("💥 FLOW ERROR: JWT token expired")
        logger.warning("JWT token expired")
        return None
    except jwt.InvalidTokenError as e:
        print(f"💥 FLOW ERROR: Invalid JWT token: {e}")
        logger.warning(f"Invalid JWT token: {e}")
        return None
    except Exception as e:
        print(f"💥 FLOW ERROR: JWT decoding error: {e}")
        logger.error(f"JWT decoding error: {e}")
        return None

def get_current_distributor_id():
    """Get distributor ID from JWT token"""
    print("🔍 FLOW: Starting get_current_distributor_id()")
    try:
        payload = decode_jwt_payload()
        if not payload:
            print("❌ FLOW: No valid JWT payload found for distributor ID")
            logger.debug("No valid JWT payload found for distributor ID")
            return 'null'
            
        print("🔍 FLOW: Payload received, extracting distributorId...")
        distributor_id = payload.get('distributorId')
        if distributor_id:
            print(f"✅ FLOW: Found distributorId: {distributor_id}")
            logger.info(f"JWT: Retrieved distributorId {distributor_id} for user {payload.get('userName', 'unknown')}")
            return distributor_id
        else:
            print("❌ FLOW: JWT token missing distributorId field")
            logger.warning("JWT token missing distributorId field")
            return 'null'
            
    except Exception as e:
        print(f"💥 FLOW ERROR: Error getting distributor ID from JWT: {e}")
        logger.error(f"Error getting distributor ID from JWT: {e}")
        return 'null'

def get_current_user_name():
    """Get username from JWT token"""
    print("🔍 FLOW: Starting get_current_user_name()")
    try:
        payload = decode_jwt_payload()
        if not payload:
            print("❌ FLOW: No valid JWT payload found for username")
            logger.debug("No valid JWT payload found for username")
            return 'null'
            
        print("🔍 FLOW: Payload received, extracting userName...")
        user_name = payload.get('userName')
        if user_name:
            print(f"✅ FLOW: Found userName: {user_name}")
            logger.info(f"JWT: Retrieved userName {user_name}")
            return user_name
        else:
            print("❌ FLOW: JWT token missing userName field")
            logger.warning("JWT token missing userName field")
            return 'null'
            
    except Exception as e:
        print(f"💥 FLOW ERROR: Error getting username from JWT: {e}")
        logger.error(f"Error getting username from JWT: {e}")
        return 'null'

def get_current_user_role():
    """Get user role from JWT token"""
    try:
        payload = decode_jwt_payload()
        if not payload:
            return 'null'
            
        role = payload.get('role')
        if role:
            logger.info(f"JWT: Retrieved role {role}")
            return role
        else:
            logger.warning("JWT token missing role field")
            return 'null'
            
    except Exception as e:
        logger.error(f"Error getting role from JWT: {e}")
        return 'null'

# Debug function to see what's in the JWT
def debug_jwt():
    """Debug function to see JWT contents"""
    import json
    print("🔍 FLOW: Starting debug_jwt()")
    try:
        payload = decode_jwt_payload()
        if payload:
            print("✅ FLOW: Payload found, creating debug info...")
            debug_info = {
                'distributorId': payload.get('distributorId'),
                'userName': payload.get('userName'),
                'role': payload.get('role'),
                'exp': payload.get('exp'),
                'iat': payload.get('iat'),
                'all_keys': list(payload.keys())
            }
            print(f"🔍 FLOW: Debug info created: {debug_info}")
            return json.dumps(debug_info)
        print("❌ FLOW: No payload found")
        return json.dumps({'error': 'No valid JWT found'})
    except Exception as e:
        print(f"💥 FLOW ERROR: Debug JWT error: {e}")
        return json.dumps({'error': str(e)})

def debug_request():
    """Debug function to see request information"""
    import json
    print("🔍 FLOW: Starting debug_request()")
    try:
        debug_info = {
            'url': str(request.url),
            'args': dict(request.args),
            'headers': dict(request.headers),
            'cookies': dict(request.cookies),
            'method': request.method
        }
        print(f"🔍 FLOW: Request debug info: {debug_info}")
        return json.dumps(debug_info, indent=2)
    except Exception as e:
        print(f"💥 FLOW ERROR: Debug request error: {e}")
        return json.dumps({'error': str(e)})

# Make JWT functions available in Jinja templates
JINJA_CONTEXT_ADDONS = {
    'get_current_distributor_id': get_current_distributor_id,
    'get_current_user_name': get_current_user_name,
    'get_current_user_role': get_current_user_role,
    'debug_jwt': debug_jwt,
    'debug_request': debug_request,
}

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

# The SQLAlchemy connection string.
SQLALCHEMY_DATABASE_URI = (
    f"{DATABASE_DIALECT}://"
    f"{DATABASE_USER}:{DATABASE_PASSWORD}@"
    f"{DATABASE_HOST}:{DATABASE_PORT}/{DATABASE_DB}"
)

# Use environment variable if set, otherwise construct from components
# This MUST take precedence over any other configuration
SQLALCHEMY_EXAMPLES_URI = os.getenv(
    "SUPERSET__SQLALCHEMY_EXAMPLES_URI",
    (
        f"{DATABASE_DIALECT}://"
        f"{EXAMPLES_USER}:{EXAMPLES_PASSWORD}@"
        f"{EXAMPLES_HOST}:{EXAMPLES_PORT}/{EXAMPLES_DB}"
    ),
)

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

# Updated FEATURE_FLAGS with embedding support
FEATURE_FLAGS = {
    "ALERT_REPORTS": True,
    "EMBEDDED_SUPERSET": True,
    "DASHBOARD_NATIVE_FILTERS": True,
    "ENABLE_TEMPLATE_PROCESSING": True,
}

# Allow iframe embedding
TALISMAN_ENABLED = False

# CORS settings for your React app
CORS_OPTIONS = {
    'supports_credentials': True,
    'allow_headers': [
        'X-CSRFToken', 'Content-Type', 'Origin', 'Authorization',
        'Accept', 'User-Agent', 'Cache-Control', 'Keep-Alive'
    ],
    'resources': {
        '/api/*': {'origins': ['http://localhost:3000', 'http://localhost:8080']},
        '/superset/*': {'origins': ['http://localhost:3000', 'http://localhost:8080']},
    }
}

ALERT_REPORTS_NOTIFICATION_DRY_RUN = True
WEBDRIVER_BASEURL = f"http://superset_app{os.environ.get('SUPERSET_APP_ROOT', '/')}/"
WEBDRIVER_BASEURL_USER_FRIENDLY = (
    f"http://localhost:8888/{os.environ.get('SUPERSET_APP_ROOT', '/')}/"
)
SQLLAB_CTAS_NO_LIMIT = True

log_level_text = os.getenv("SUPERSET_LOG_LEVEL", "INFO")
LOG_LEVEL = getattr(logging, log_level_text.upper(), logging.INFO)

if os.getenv("CYPRESS_CONFIG") == "true":
    # When running the service as a cypress backend, we need to import the config
    # located @ tests/integration_tests/superset_test_config.py
    base_dir = os.path.dirname(__file__)
    module_folder = os.path.abspath(
        os.path.join(base_dir, "../../tests/integration_tests/")
    )
    sys.path.insert(0, module_folder)
    from superset_test_config import *  # noqa

    sys.path.pop(0)

#
# Optionally import superset_config_docker.py (which will have been included on
# the PYTHONPATH) in order to allow for local settings to be overridden
#
try:
    import superset_config_docker
    from superset_config_docker import *  # noqa: F403

    logger.info(
        "Loaded your Docker configuration at [%s]", superset_config_docker.__file__
    )
except ImportError:
    logger.info("Using default Docker config...")