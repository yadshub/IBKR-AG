
from flask import Flask
from flask_socketio import SocketIO
from config import DASHBOARD_CONFIG, SECURITY_CONFIG
import logging
import os

logger = logging.getLogger(__name__)

# Initialize Flask app and SocketIO
app = Flask(__name__)
_configured_secret = SECURITY_CONFIG.get('secret_key')
if not _configured_secret or _configured_secret == 'dev-key-change-in-production':
    _configured_secret = os.urandom(32).hex()
app.config['SECRET_KEY'] = _configured_secret
app.config['TEMPLATES_AUTO_RELOAD'] = bool(DASHBOARD_CONFIG.get('debug', False))

_port = int(os.environ.get('PORT', DASHBOARD_CONFIG.get('port', 5000)))
_default_origins = [
    f"http://localhost:{_port}",
    f"http://127.0.0.1:{_port}",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
_cors_origins = DASHBOARD_CONFIG.get('cors_allowed_origins', _default_origins)

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins=_cors_origins, logger=False, engineio_logger=False, async_mode='threading')

# Import routes and events to register them
# These imports must be at the end to avoid circular imports during initialization
from . import routes
from . import events
