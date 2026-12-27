#!/usr/bin/env python3
"""
Enhanced IBKR Portfolio Dashboard - Production Entry Point
Comprehensive dashboard with real-time data, AI analysis, and advanced features
"""
import logging
import sys
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Ensure the current directory is in the python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

from dashboard_app import app, socketio
from config import DASHBOARD_CONFIG

# Configure logging
logging.basicConfig(
    level=getattr(logging, DASHBOARD_CONFIG.get('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("dashboard_enhanced.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

if __name__ == '__main__':
    try:
        host = DASHBOARD_CONFIG.get('HOST', '0.0.0.0')
        port = int(os.environ.get('PORT', DASHBOARD_CONFIG.get('PORT', 5000)))
        debug = DASHBOARD_CONFIG.get('DEBUG', False)
        
        logger.info(f"Starting IBKR Enhanced Dashboard on {host}:{port}")
        logger.info("Initializing application components...")
        
        # Run the application with SocketIO
        socketio.run(
            app, 
            host=host, 
            port=port, 
            debug=debug, 
            allow_unsafe_werkzeug=True
        )
        
    except Exception as e:
        logger.critical(f"Failed to start dashboard: {e}")
        sys.exit(1)