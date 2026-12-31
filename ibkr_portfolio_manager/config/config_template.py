"""
Enhanced Dashboard Configuration Template
Copy this to config.py and customize your settings
Generated on 2025-09-08 21:03:38
"""

import os
from typing import Dict, Any

# IBKR Connection Settings
IBKR_CONFIG = {
   'host': os.getenv('IBKR_HOST', '127.0.0.1'),
   'port': int(os.getenv('IBKR_PORT', '7497')),  # 7497 for paper, 7496 for live
   'client_id': int(os.getenv('IBKR_CLIENT_ID', '1')),
   'timeout': 10,
   'auto_connect': False,  # Set to True for automatic connection
   'reconnect_attempts': 3,
   'reconnect_delay': 5,  # seconds
   'trading_mode': os.getenv('TRADING_MODE', 'paper')  # 'paper' or 'live'
}

# Enhanced Dashboard Settings
DASHBOARD_CONFIG = {
   'host': os.getenv('DASHBOARD_HOST', '127.0.0.1'),
   'port': int(os.getenv('DASHBOARD_PORT', '5000')),
   'debug': os.getenv('DASHBOARD_DEBUG', 'false').lower() == 'true',
   'update_interval': 30,  # seconds between updates
   'max_history_hours': 24,  # hours of data to keep
   'auto_refresh': True,
   'paper_trading_only': True,  # Safety setting - keep True for testing
   'enable_trading': False,  # Set to True to enable actual trading
   'max_concurrent_connections': 100
}

# API Keys (obtain from respective providers)
API_KEYS = {
   # Alpha Vantage (free tier: 5 calls/min, 500 calls/day)
   'alpha_vantage': os.getenv('ALPHA_VANTAGE_API_KEY'),
   
   # News API (free tier: 1000 requests/month)
   'newsapi': os.getenv('NEWS_API_KEY'),
   
   # Finnhub (free tier: 60 calls/minute)
   'finnhub': os.getenv('FINNHUB_API_KEY'),
   
   # Quandl (optional, for additional data)
   'quandl': os.getenv('QUANDL_API_KEY'),
}

# Risk Management Settings
RISK_CONFIG = {
   'max_position_size_pct': 0.15,  # 15% max single position
   'max_sector_concentration': 0.30,  # 30% max sector exposure
   'max_daily_loss_pct': 0.02,     # 2% max daily portfolio loss
   'max_portfolio_risk_score': 75,  # Risk score threshold
   'enable_risk_alerts': True,
   'margin_alert_threshold': 0.8,   # 80% margin usage warning
   'stop_loss_default': 0.10,      # 10% default stop loss
   'position_timeout_hours': 168   # 1 week max position hold
}

# Strategy Engine Settings
STRATEGY_CONFIG = {
   'paper_trading_mode': True,  # ALWAYS start in paper mode
   'max_trades_per_day': 10,
   'min_signal_confidence': 0.4,  # Minimum confidence for signals
   'enable_auto_trading': False,  # Manual approval required
   'position_sizing_method': 'fixed_percentage',  # or 'kelly', 'equal_weight'
   'max_strategies_active': 5,
   'backtest_days': 252,  # Days for backtesting
   'enable_strategy_rotation': False
}

# Monitoring and Alerts
MONITORING_CONFIG = {
   'refresh_interval': 30,  # seconds
   'save_snapshots': True,
   'snapshot_interval': 300,  # 5 minutes
   'snapshot_directory': 'snapshots',
   'max_snapshots': 1000,  # Keep last 1000 snapshots
   'enable_heartbeat': True,
   'heartbeat_interval': 60  # seconds
}

# Logging Configuration  
LOGGING_CONFIG = {
   'level': 'INFO',  # DEBUG, INFO, WARNING, ERROR, CRITICAL
   'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
   'log_to_file': True,
   'log_filename': 'logs/enhanced_dashboard.log',
   'max_log_size_mb': 10,
   'backup_count': 5,
   'log_rotation': True,
   'enable_structured_logging': True
}

# Alert and Notification Configuration
ALERT_CONFIG = {
   'enable_email_alerts': False,
   'enable_push_notifications': False,
   'enable_slack_alerts': False,
   
   'email_settings': {
       'smtp_server': 'smtp.gmail.com',
       'smtp_port': 587,
       'use_tls': True,
       'username': os.getenv('EMAIL_USERNAME'),
       'password': os.getenv('EMAIL_PASSWORD'),  # Use app password for Gmail
       'recipients': [],  # List of email addresses
       'subject_prefix': '[IBKR Dashboard]'
   },
   
   'slack_settings': {
       'webhook_url': os.getenv('SLACK_WEBHOOK_URL'),
       'channel': '#trading-alerts',
       'username': 'IBKR Dashboard'
   },
   
   'alert_thresholds': {
       'portfolio_loss_threshold': -1000,  # USD
       'position_change_threshold': 0.10,  # 10%
       'risk_score_threshold': 80,
       'margin_threshold': 0.85,  # 85%
       'connection_timeout': 300  # 5 minutes
   }
}

# Data Export Settings
EXPORT_CONFIG = {
   'auto_export': False,
   'export_format': 'json',  # json, csv, excel
   'export_frequency': 'daily',  # hourly, daily, weekly
   'export_directory': 'exports',
   'include_historical_data': True,
   'compress_exports': True,
   'retention_days': 90  # Days to keep exports
}

# LLM Configuration
LLM_CONFIG = {
    'gemini_model': 'gemini-4-helium',  # Default: fast, efficient Gemini 4 model (free tier available)
    'claude_default_model': 'claude-sonnet-5-6',
    'claude_haiku_model': 'claude-haiku-5-5',
    'google_api_key_env': 'GOOGLE_API_KEY',
    'anthropic_api_key_env': 'ANTHROPIC_API_KEY',
}

# Security Settings
SECURITY_CONFIG = {
   'enable_authentication': False,  # Set to True for multi-user
   'session_timeout': 3600,  # 1 hour
   'max_login_attempts': 3,
   'enable_2fa': False,
   'allowed_ips': ['127.0.0.1', 'localhost'],  # Restrict access
   'enable_ssl': False,  # Set to True for HTTPS
   'secret_key': os.getenv('FLASK_SECRET_KEY', 'dev-key-change-in-production')
}

# Performance Settings
PERFORMANCE_CONFIG = {
   'enable_caching': True,
   'cache_timeout': 60,  # seconds
   'max_memory_usage_mb': 512,
   'enable_compression': True,
   'batch_size': 100,  # For bulk operations
   'connection_pool_size': 10
}

def get_config(section: str = None) -> Dict[str, Any]:
   """
   Get configuration settings
   
   Args:
       section: Specific section to retrieve
       
   Returns:
       Dictionary containing configuration settings
   """
   all_configs = {
       'ibkr': IBKR_CONFIG,
       'dashboard': DASHBOARD_CONFIG,
       'api_keys': API_KEYS,
       'risk': RISK_CONFIG,
       'strategy': STRATEGY_CONFIG,
       'monitoring': MONITORING_CONFIG,
       'logging': LOGGING_CONFIG,
       'alerts': ALERT_CONFIG,
       'export': EXPORT_CONFIG,
       'llm': LLM_CONFIG,
       'security': SECURITY_CONFIG,
       'performance': PERFORMANCE_CONFIG
   }
   
   if section:
       return all_configs.get(section, {})
   return all_configs

def validate_config():
   """Validate configuration settings"""
   errors = []
   warnings = []
   
   # Check IBKR settings
   if IBKR_CONFIG['port'] not in [7496, 7497, 4000, 4001]:
       warnings.append("IBKR port should be 7496/7497 (TWS) or 4000/4001 (Gateway)")
   
   # Check API keys
   if not any(API_KEYS.values()):
       warnings.append("No API keys configured - some features will be limited")
   
   # Check risk settings
   if RISK_CONFIG['max_position_size_pct'] > 0.5:
       errors.append("Maximum position size should not exceed 50%")
   
   # Security checks
   if SECURITY_CONFIG['secret_key'] == 'dev-key-change-in-production':
       warnings.append("Default secret key detected - change for production")
   
   return errors, warnings

# Create necessary directories
for directory in ['logs', 'snapshots', 'exports', 'data']:
   os.makedirs(directory, exist_ok=True)

# Run validation on import
if __name__ == '__main__':
   errors, warnings = validate_config()
   
   if errors:
       print("Configuration errors:")
       for error in errors:
           print(f"  - {error}")
   
   if warnings:
       print("Configuration warnings:")
       for warning in warnings:
           print(f"  - {warning}")
   
   if not errors and not warnings:
       print("Configuration validation passed")
