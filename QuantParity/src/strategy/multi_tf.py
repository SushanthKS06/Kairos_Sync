"""
Multi-timeframe trading strategy implementation.
"""

import pandas as pd
import ta
from typing import Tuple
from .base import StrategyBase
from ..utils.data import synchronize_multi_tf

class MultiTimeframeStrategy(StrategyBase):
    """Multi-timeframe strategy using EMA, ATR, and RSI indicators with dynamic risk management."""
    
    def __init__(self, config):
        super().__init__(config)
        self.consecutive_losses = 0
        self.daily_start_equity = None
        self.trailing_stop = None
    
    def prepare_data(self, df_15m: pd.DataFrame, df_1h: pd.DataFrame) -> pd.DataFrame:
        """Prepare data with technical indicators."""
        # Add 15m indicators
        df_15m['ema20'] = ta.trend.EMAIndicator(df_15m['close'], window=20).ema_indicator()
        df_15m['ema50'] = ta.trend.EMAIndicator(df_15m['close'], window=50).ema_indicator()
        df_15m['atr'] = ta.volatility.AverageTrueRange(
            df_15m['high'], df_15m['low'], df_15m['close'], window=14
        ).average_true_range()
        
        # Add 1h indicators
        df_1h['rsi'] = ta.momentum.RSIIndicator(df_1h['close'], window=14).rsi()
        
        # Synchronize timeframes
        self.current_data = synchronize_multi_tf(df_15m, df_1h)
        return self.current_data
    
    def generate_signal(self) -> str:
        """Generate trading signal based on multi-timeframe conditions."""
        if self.current_data is None or len(self.current_data) == 0:
            return 'HOLD'
        
        latest = self.current_data.iloc[-1]
        
        # Check for valid indicators
        if pd.isna(latest['ema20']) or pd.isna(latest['ema50']) or pd.isna(latest['rsi_1h']):
            return 'HOLD'
        
        # Signal logic
        if latest['ema20'] > latest['ema50'] and latest['rsi_1h'] > 50:
            return 'LONG'
        elif latest['ema20'] < latest['ema50'] and latest['rsi_1h'] < 50:
            return 'SHORT'
        else:
            return 'HOLD'
    
    def compute_position_size(self, equity: float) -> float:
        """Compute position size with enhanced risk management."""
        if self.current_data is None or len(self.current_data) == 0:
            return 0.0
        
        # Check daily drawdown limit
        if self.daily_start_equity is None:
            self.daily_start_equity = equity
        
        daily_dd = (self.daily_start_equity - equity) / self.daily_start_equity
        if daily_dd > self.config.max_daily_dd_percent:
            return 0.0  # Kill switch activated
        
        # Reduce size after consecutive losses
        size_multiplier = 1.0
        if self.consecutive_losses >= self.config.max_consecutive_losses:
            size_multiplier = 0.5
        
        latest = self.current_data.iloc[-1]
        atr = latest['atr']
        
        if pd.isna(atr) or atr <= 0:
            return 0.0
        
        base_size = (self.config.risk_fraction * equity) / atr
        return base_size * size_multiplier
    
    def compute_stop_loss_tp(self, entry_price: float, direction: str) -> Tuple[float, float]:
        """Compute stop loss and take profit levels."""
        if self.current_data is None or len(self.current_data) == 0:
            return entry_price, entry_price
        
        latest = self.current_data.iloc[-1]
        atr = latest['atr']
        
        if pd.isna(atr) or atr <= 0:
            return entry_price, entry_price
        
        if direction == 'LONG':
            stop_loss = entry_price - (atr * self.config.atr_multiplier_sl)
            take_profit = entry_price + (atr * self.config.atr_multiplier_tp)
        else:  # SHORT
            stop_loss = entry_price + (atr * self.config.atr_multiplier_sl)
            take_profit = entry_price - (atr * self.config.atr_multiplier_tp)
        
        return stop_loss, take_profit
    
    def update_trailing_stop(self, current_price: float, direction: str) -> float:
        """Update trailing stop loss based on current price."""
        if self.current_data is None or len(self.current_data) == 0:
            return current_price
        
        latest = self.current_data.iloc[-1]
        atr = latest['atr']
        
        if pd.isna(atr) or atr <= 0:
            return current_price
        
        if direction == 'LONG':
            new_stop = current_price - (atr * self.config.trailing_atr_multiplier)
            if self.trailing_stop is None or new_stop > self.trailing_stop:
                self.trailing_stop = new_stop
        else:  # SHORT
            new_stop = current_price + (atr * self.config.trailing_atr_multiplier)
            if self.trailing_stop is None or new_stop < self.trailing_stop:
                self.trailing_stop = new_stop
        
        return self.trailing_stop
    
    def update_trade_result(self, pnl: float) -> None:
        """Update consecutive losses counter."""
        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0