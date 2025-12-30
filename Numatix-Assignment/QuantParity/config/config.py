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
        
        # Execution Realism
        self.slippage_bps: float = float(os.getenv('SLIPPAGE_BPS', '5.0'))  # basis points
        self.maker_fee_bps: float = float(os.getenv('MAKER_FEE_BPS', '10.0'))  # basis points
        self.taker_fee_bps: float = float(os.getenv('TAKER_FEE_BPS', '10.0'))  # basis points
        self.latency_ms: int = int(os.getenv('LATENCY_MS', '100'))  # milliseconds
        self.volatility_slippage_multiplier: float = float(os.getenv('VOLATILITY_SLIPPAGE_MULTIPLIER', '2.0'))
        self.dry_run_mode: bool = os.getenv('DRY_RUN_MODE', 'False').lower() == 'true'
        
        # Advanced Risk Controls
        self.max_exposure_time_pct: float = float(os.getenv('MAX_EXPOSURE_TIME_PCT', '0.8'))  # 80% max time in market
        self.equity_cap_multiplier: float = float(os.getenv('EQUITY_CAP_MULTIPLIER', '0.1'))  # 10% max per trade
        self.cooldown_hours_after_loss: int = int(os.getenv('COOLDOWN_HOURS_AFTER_LOSS', '4'))
        self.max_drawdown_killswitch: float = float(os.getenv('MAX_DRAWDOWN_KILLSWITCH', '0.15'))  # 15% max DD
        
        # Exchange Configuration
        self.exchange_name: str = os.getenv('EXCHANGE_NAME', 'binance')  # binance, bybit, coinbase
        
        # Stress Testing
        self.enable_stress_testing: bool = os.getenv('ENABLE_STRESS_TESTING', 'False').lower() == 'true'
        self.volatility_shock_multiplier: float = float(os.getenv('VOLATILITY_SHOCK_MULTIPLIER', '3.0'))
        self.gap_shock_percentage: float = float(os.getenv('GAP_SHOCK_PERCENTAGE', '0.05'))  # 5% gap
        
        # Trade Quality Filters (New)
        self.max_exposure_percent: float = float(os.getenv('MAX_EXPOSURE_PERCENT', '50.0'))
        self.regime_adx_threshold: float = float(os.getenv('REGIME_ADX_THRESHOLD', '25.0'))
        self.regime_bbw_threshold: float = float(os.getenv('REGIME_BBW_THRESHOLD', '0.1'))
        self.stack_filters_required: int = int(os.getenv('STACK_FILTERS_REQUIRED', '2'))

        # Execution Cost Control (New)
        self.maker_only_mode: bool = os.getenv('MAKER_ONLY_MODE', 'False').lower() == 'true'
        self.slippage_cut_threshold_bps: float = float(os.getenv('SLIPPAGE_CUT_THRESHOLD_BPS', '10.0'))

        # Time-based Filters (New)
        self.allowed_trading_start_hour: int = int(os.getenv('ALLOWED_TRADING_START_HOUR', '0'))
        self.allowed_trading_end_hour: int = int(os.getenv('ALLOWED_TRADING_END_HOUR', '23'))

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
        if self.slippage_bps < 0:
            raise ValueError("SLIPPAGE_BPS must be non-negative")
        if self.maker_fee_bps < 0 or self.taker_fee_bps < 0:
            raise ValueError("Fee basis points must be non-negative")
        if self.max_exposure_time_pct <= 0 or self.max_exposure_time_pct > 1:
            raise ValueError("MAX_EXPOSURE_TIME_PCT must be between 0 and 1")
        if self.equity_cap_multiplier <= 0 or self.equity_cap_multiplier > 1:
            raise ValueError("EQUITY_CAP_MULTIPLIER must be between 0 and 1")
        if self.max_drawdown_killswitch <= 0 or self.max_drawdown_killswitch > 1:
            raise ValueError("MAX_DRAWDOWN_KILLSWITCH must be between 0 and 1")
        
        # New Validations
        if not 0 <= self.max_exposure_percent <= 100:
            raise ValueError("MAX_EXPOSURE_PERCENT must be between 0 and 100")
        if self.regime_adx_threshold < 0:
            raise ValueError("REGIME_ADX_THRESHOLD must be non-negative")
        if self.stack_filters_required < 0:
            raise ValueError("STACK_FILTERS_REQUIRED must be non-negative")
        if not 0 <= self.allowed_trading_start_hour <= 23:
            raise ValueError("ALLOWED_TRADING_START_HOUR must be between 0 and 23")
        if not 0 <= self.allowed_trading_end_hour <= 23:
            raise ValueError("ALLOWED_TRADING_END_HOUR must be between 0 and 23")
        if self.slippage_cut_threshold_bps < 0:
            raise ValueError("SLIPPAGE_CUT_THRESHOLD_BPS must be non-negative")

    def __repr__(self) -> str:
        """String representation of config (without sensitive data)."""
        return (f"Config(symbol={self.symbol}, risk_fraction={self.risk_fraction}, "
                f"exchange={self.exchange_name}, slippage_bps={self.slippage_bps}, "
                f"dry_run={self.dry_run_mode})")