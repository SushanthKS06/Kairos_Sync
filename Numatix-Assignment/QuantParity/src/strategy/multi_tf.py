"""
Multi-timeframe trading strategy implementation.
"""

import pandas as pd
import ta
from typing import Tuple
from collections import deque
import warnings
from .base import StrategyBase
from ..utils.data import synchronize_multi_tf

class MultiTimeframeStrategy(StrategyBase):
    """Multi-timeframe strategy using EMA, ATR, and RSI indicators with dynamic risk management."""
    
    def __init__(self, config):
        super().__init__(config)
        self.consecutive_losses = 0
        self.daily_start_equity = None
        self.trailing_stop = None
        self.last_loss_time = None
        self.total_exposure_time = 0
        self.total_elapsed_time = 0
        self.peak_equity = None
        self.current_drawdown = 0

        # New attributes for enhanced filters
        self.recent_signals = deque(maxlen=100) # For exposure calculation
        self.trades_blocked_exposure = 0
        self.trades_blocked_regime = 0
        self.trades_blocked_timefilter = 0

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
        
        # REGIME indicators (1h)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=RuntimeWarning)
            adx_indicator = ta.trend.ADXIndicator(df_1h['high'], df_1h['low'], df_1h['close'], window=14)
            df_1h['adx'] = adx_indicator.adx()
        bb_indicator = ta.volatility.BollingerBands(df_1h['close'], window=20)
        df_1h['bbw'] = (bb_indicator.bollinger_hband() - bb_indicator.bollinger_lband()) / bb_indicator.bollinger_mavg()
        
        # STACK filters indicators (15m)
        df_15m['cci'] = ta.trend.CCIIndicator(df_15m['high'], df_15m['low'], df_15m['close'], window=20).cci()
        df_15m['vwap'] = ta.volume.VolumeWeightedAveragePrice(df_15m['high'], df_15m['low'], df_15m['close'], df_15m['volume']).volume_weighted_average_price()

        # Synchronize timeframes
        self.current_data = synchronize_multi_tf(df_15m, df_1h)
        return self.current_data

    def _is_time_allowed(self) -> bool:
        """Check if current time is within allowed trading hours."""
        if self.current_data is None or len(self.current_data) == 0:
            return False
        
        latest_time = self.current_data.index[-1]
        return self.config.allowed_trading_start_hour <= latest_time.hour <= self.config.allowed_trading_end_hour

    def _is_exposure_ok(self) -> bool:
        """Check if recent trade exposure is within limits."""
        if not self.recent_signals:
            return True
        
        exposure_ratio = sum(1 for s in self.recent_signals if s != 'HOLD') / len(self.recent_signals)
        return exposure_ratio * 100 < self.config.max_exposure_percent

    def _is_regime_strong(self) -> bool:
        """Check if the market regime indicates a strong trend."""
        latest = self.current_data.iloc[-1]
        if pd.isna(latest['adx_1h']) or pd.isna(latest['bbw_1h']):
            return False
        
        is_adx_strong = latest['adx_1h'] > self.config.regime_adx_threshold
        # Check if Bollinger Band Width is expanding (current > previous)
        if len(self.current_data) > 1:
            prev_bbw = self.current_data.iloc[-2]['bbw_1h']
            is_bbw_expanding = latest['bbw_1h'] > prev_bbw
        else:
            is_bbw_expanding = False
            
        return is_adx_strong and is_bbw_expanding

    def evaluate_filters(self, direction: str) -> int:
        """Evaluate stacked alpha filters to confirm a trade signal."""
        latest = self.current_data.iloc[-1]
        confirmations = 0
        
        # Filter 1: CCI
        if pd.notna(latest['cci']):
            if direction == 'LONG' and latest['cci'] > 100:
                confirmations += 1
            elif direction == 'SHORT' and latest['cci'] < -100:
                confirmations += 1
        
        # Filter 2: VWAP
        if pd.notna(latest['vwap']):
            if direction == 'LONG' and latest['close'] > latest['vwap']:
                confirmations += 1
            elif direction == 'SHORT' and latest['close'] < latest['vwap']:
                confirmations += 1

        return confirmations

    def generate_signal(self) -> str:
        """Generate trading signal based on multi-timeframe conditions and filters."""
        if self.current_data is None or len(self.current_data) == 0:
            return 'HOLD'
        
        latest = self.current_data.iloc[-1]
        
        if pd.isna(latest['ema20']) or pd.isna(latest['ema50']) or pd.isna(latest['rsi_1h']):
            return 'HOLD'

        # 1. Base Signal
        base_signal = 'HOLD'
        if latest['ema20'] > latest['ema50'] and latest['rsi_1h'] > 50:
            base_signal = 'LONG'
        elif latest['ema20'] < latest['ema50'] and latest['rsi_1h'] < 50:
            base_signal = 'SHORT'
        
        self.recent_signals.append(base_signal)
        
        if base_signal == 'HOLD':
            return 'HOLD'

        # 2. Time Filter
        if not self._is_time_allowed():
            self.trades_blocked_timefilter += 1
            return 'HOLD'

        # 3. Exposure Filter
        if not self._is_exposure_ok():
            self.trades_blocked_exposure += 1
            return 'HOLD'
            
        # 4. Regime Filter
        if not self._is_regime_strong():
            self.trades_blocked_regime += 1
            return 'HOLD'
            
        # 5. Stacked Alpha Filters
        confirmations = self.evaluate_filters(base_signal)
        if confirmations < self.config.stack_filters_required:
            return 'HOLD'

        return base_signal

    def compute_position_size(self, equity: float, current_time=None) -> float:
        """Compute position size with advanced risk management."""
        if self.current_data is None or len(self.current_data) == 0:
            return 0.0
        
        # Update peak equity and drawdown
        if self.peak_equity is None or equity > self.peak_equity:
            self.peak_equity = equity
        self.current_drawdown = (self.peak_equity - equity) / self.peak_equity
        
        # Kill switch: stop trading if max drawdown exceeded
        if self.current_drawdown > self.config.max_drawdown_killswitch:
            return 0.0
        
        # Check daily drawdown limit
        if self.daily_start_equity is None:
            self.daily_start_equity = equity
        
        daily_dd = (self.daily_start_equity - equity) / self.daily_start_equity
        if daily_dd > self.config.max_daily_dd_percent:
            return 0.0
        
        # Cooldown period after large losses
        if self.last_loss_time and current_time:
            hours_since_loss = (current_time - self.last_loss_time).total_seconds() / 3600
            if hours_since_loss < self.config.cooldown_hours_after_loss:
                return 0.0
        
        # Exposure throttling: limit time in market
        if self.total_elapsed_time > 0:
            exposure_ratio = self.total_exposure_time / self.total_elapsed_time
            if exposure_ratio > self.config.max_exposure_time_pct:
                return 0.0
        
        # Reduce size after consecutive losses
        size_multiplier = 1.0
        if self.consecutive_losses >= self.config.max_consecutive_losses:
            size_multiplier = 0.5
        
        # Apply drawdown-based size reduction
        if self.current_drawdown > 0.05:  # 5% drawdown threshold
            size_multiplier *= (1 - self.current_drawdown)
        
        latest = self.current_data.iloc[-1]
        atr = latest['atr']
        
        if pd.isna(atr) or atr <= 0:
            return 0.0
        
        # Base size calculation
        base_size = (self.config.risk_fraction * equity) / atr
        
        # Apply equity cap: never risk more than X% of equity per trade
        max_position_value = equity * self.config.equity_cap_multiplier
        current_price = latest['close']
        max_size_by_cap = max_position_value / current_price
        
        final_size = min(base_size * size_multiplier, max_size_by_cap)
        return final_size
    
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
        """Update ATR trailing stop that tightens as trade moves in favor."""
        if self.current_data is None or len(self.current_data) == 0:
            return current_price
        
        latest = self.current_data.iloc[-1]
        atr = latest['atr']
        
        if pd.isna(atr) or atr <= 0:
            return current_price
        
        # Calculate base trailing distance
        base_distance = atr * self.config.trailing_atr_multiplier
        
        # Tighten trailing stop as trade moves in favor (progressive tightening)
        if self.trailing_stop is not None:
            if direction == 'LONG':
                # For longs, calculate how much price has moved up from trailing stop
                price_improvement = current_price - self.trailing_stop
                if price_improvement > 0:
                    # Tighten the trailing distance by 10% for every ATR of improvement
                    tightening_factor = max(0.5, 1 - (price_improvement / atr) * 0.1)
                    base_distance *= tightening_factor
                
                new_stop = current_price - base_distance
                if self.trailing_stop is None or new_stop > self.trailing_stop:
                    self.trailing_stop = new_stop
            else:  # SHORT
                # For shorts, calculate how much price has moved down from trailing stop
                price_improvement = self.trailing_stop - current_price
                if price_improvement > 0:
                    # Tighten the trailing distance by 10% for every ATR of improvement
                    tightening_factor = max(0.5, 1 - (price_improvement / atr) * 0.1)
                    base_distance *= tightening_factor
                
                new_stop = current_price + base_distance
                if self.trailing_stop is None or new_stop < self.trailing_stop:
                    self.trailing_stop = new_stop
        else:
            # Initialize trailing stop
            if direction == 'LONG':
                self.trailing_stop = current_price - base_distance
            else:
                self.trailing_stop = current_price + base_distance
        
        return self.trailing_stop
    
    def update_trade_result(self, pnl: float, trade_duration_hours: float = 0, current_time=None) -> None:
        """Update consecutive losses counter and exposure tracking."""
        # Update exposure time tracking
        self.total_exposure_time += trade_duration_hours
        
        if pnl < 0:
            self.consecutive_losses += 1
            # Record time of loss for cooldown period
            if current_time and abs(pnl) > (self.peak_equity or 10000) * 0.02:  # Large loss > 2% of peak equity
                self.last_loss_time = current_time
        else:
            self.consecutive_losses = 0
            # Reset cooldown on profitable trade
            self.last_loss_time = None
    
    def update_time_tracking(self, elapsed_hours: float) -> None:
        """Update total elapsed time for exposure ratio calculation."""
        self.total_elapsed_time += elapsed_hours
    
    def get_risk_metrics(self) -> dict:
        """Get current risk metrics for monitoring."""
        exposure_ratio = (self.total_exposure_time / self.total_elapsed_time 
                         if self.total_elapsed_time > 0 else 0)
        
        return {
            'consecutive_losses': self.consecutive_losses,
            'current_drawdown': self.current_drawdown,
            'exposure_ratio': exposure_ratio,
            'peak_equity': self.peak_equity,
            'cooldown_active': (self.last_loss_time is not None),
            'killswitch_triggered': (self.current_drawdown > self.config.max_drawdown_killswitch),
            'trades_blocked_exposure': self.trades_blocked_exposure,
            'trades_blocked_regime': self.trades_blocked_regime,
            'trades_blocked_timefilter': self.trades_blocked_timefilter
        }