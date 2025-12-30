"""
Configuration module for trading system.
Loads environment variables and provides centralized config access.
"""

import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables
load_dotenv()

class Config:
    """Configuration class that loads and validates environment variables."""
    
    def __init__(self):
        """Initialize configuration with environment variables."""
        # API Configuration
        self.api_key: str = os.getenv('BINANCE_API_KEY', '')
        self.api_secret: str = os.getenv('BINANCE_SECRET_KEY', '')
        self.base_url: str = os.getenv('BINANCE_BASE_URL', 'https://testnet.binance.vision')
        
        # Trading Configuration
        self.symbol: str = os.getenv('SYMBOL', 'BTCUSDT')
        self.risk_fraction: float = float(os.getenv('RISK_FRACTION', '0.02'))
        self.atr_multiplier_sl: float = float(os.getenv('ATR_MULTIPLIER_SL', '2.0'))
        self.atr_multiplier_tp: float = float(os.getenv('ATR_MULTIPLIER_TP', '3.0'))
        
        # Enhanced Risk Management
        self.max_daily_dd_percent: float = float(os.getenv('MAX_DAILY_DD_PERCENT', '0.05'))
        self.max_consecutive_losses: int = int(os.getenv('MAX_CONSECUTIVE_LOSSES', '3'))
        self.trailing_atr_multiplier: float = float(os.getenv('TRAILING_ATR_MULTIPLIER', '1.5'))
        
        # Execution Reliability
        self.max_order_retries: int = int(os.getenv('MAX_ORDER_RETRIES', '3'))
        self.network_retry_backoff_seconds: int = int(os.getenv('NETWORK_RETRY_BACKOFF_SECONDS', '5'))
        self.min_notional_usd: float = float(os.getenv('MIN_NOTIONAL_USD', '10'))
        
        # Validate required fields
        self._validate()
    
    def _validate(self) -> None:
        """Validate that required configuration values are present."""
        if not self.api_key:
            raise ValueError("BINANCE_API_KEY environment variable is required")
        if not self.api_secret:
            raise ValueError("BINANCE_SECRET_KEY environment variable is required")
        if self.risk_fraction <= 0 or self.risk_fraction > 1:
            raise ValueError("RISK_FRACTION must be between 0 and 1")
        if self.atr_multiplier_sl <= 0:
            raise ValueError("ATR_MULTIPLIER_SL must be positive")
        if self.atr_multiplier_tp <= 0:
            raise ValueError("ATR_MULTIPLIER_TP must be positive")
    
    def __repr__(self) -> str:
        """String representation of config (without sensitive data)."""
        return (f"Config(symbol={self.symbol}, risk_fraction={self.risk_fraction}, "
                f"atr_multiplier_sl={self.atr_multiplier_sl}, "
                f"atr_multiplier_tp={self.atr_multiplier_tp})")