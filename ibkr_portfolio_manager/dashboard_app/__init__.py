
from flask import Flask
from flask_socketio import SocketIO
from config import DASHBOARD_CONFIG
import logging
import os

# Set up logging
# logging.basicConfig(level=logging.INFO)  # Moved to production_dashboard.py
logger = logging.getLogger(__name__)

# Initialize Flask app and SocketIO
app = Flask(__name__)
app.config['SECRET_KEY'] = 'ibkr-dashboard-enhanced-production-2024'
app.config['TEMPLATES_AUTO_RELOAD'] = True

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", logger=True, engineio_logger=False, async_mode='threading')

# Import routes and events to register them
# These imports must be at the end to avoid circular imports during initialization
from . import routes
from . import events
