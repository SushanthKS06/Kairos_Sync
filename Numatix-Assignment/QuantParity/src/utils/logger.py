"""
Logging utilities for the trading system.
"""

import logging
from datetime import datetime

def create_logger(name: str) -> logging.Logger:
    """Create a logger with timestamp formatting."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger