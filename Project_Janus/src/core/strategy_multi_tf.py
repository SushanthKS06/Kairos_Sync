import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from .strategy_base import StrategyBase
from .position_state import PositionState
from .trade_intent import TradeIntent

class MultiTimeframeStrategy(StrategyBase):
    """Multi-timeframe EMA crossover strategy with trend confirmation"""
    
    def __init__(self, config):
        super().__init__(config)
        self.position_state = PositionState()
        
        # EMA state - CRITICAL: these store previous values for crossover detection
        self.last_15m_ema20 = None
        self.last_15m_ema50 = None
        self.last_1h_ema50 = None
        self.last_1h_ema200 = None
        
    def initialize(self, data: Dict[str, pd.DataFrame]):
        """Initialize with historical data"""
        data_15m = data.get('15m')
        data_1h = data.get('1h')
        
        # Initialize EMA state from historical data if available
        if data_15m is not None and not data_15m.empty and len(data_15m) >= self.config.EMA_SLOW:
            data_15m_copy = data_15m.copy()
            data_15m_copy['ema20'] = data_15m_copy['close'].ewm(span=self.config.EMA_FAST).mean()
            data_15m_copy['ema50'] = data_15m_copy['close'].ewm(span=self.config.EMA_SLOW).mean()
            self.last_15m_ema20 = data_15m_copy['ema20'].iloc[-1]
            self.last_15m_ema50 = data_15m_copy['ema50'].iloc[-1]

        if data_1h is not None and not data_1h.empty and len(data_1h) >= self.config.EMA_TREND:
            data_1h_copy = data_1h.copy()
            data_1h_copy['ema50'] = data_1h_copy['close'].ewm(span=self.config.EMA_SLOW).mean()
            data_1h_copy['ema200'] = data_1h_copy['close'].ewm(span=self.config.EMA_TREND).mean()
            self.last_1h_ema50 = data_1h_copy['ema50'].iloc[-1]
            self.last_1h_ema200 = data_1h_copy['ema200'].iloc[-1]
            
    def on_bar(self, timestamp: pd.Timestamp, data: Dict[str, pd.Series]) -> Optional[TradeIntent]:
        """Process new bar - BACKTEST MODE"""
        bar_15m = data.get('15m')
        bar_1h = data.get('1h')
        
        if bar_15m is None:
            return None
            
        # 1) Update EMAs incrementally using previous state
        current_15m_ema20 = self._update_ema(bar_15m['close'], self.last_15m_ema20, self.config.EMA_FAST)
        current_15m_ema50 = self._update_ema(bar_15m['close'], self.last_15m_ema50, self.config.EMA_SLOW)
        
        current_1h_ema50 = self.last_1h_ema50
        current_1h_ema200 = self.last_1h_ema200
        if bar_1h is not None:
            current_1h_ema50 = self._update_ema(bar_1h['close'], self.last_1h_ema50, self.config.EMA_SLOW)
            current_1h_ema200 = self._update_ema(bar_1h['close'], self.last_1h_ema200, self.config.EMA_TREND)
            
        # 2) Capture previous EMA state BEFORE mutation
        prev_15m_ema20 = self.last_15m_ema20 or current_15m_ema20
        prev_15m_ema50 = self.last_15m_ema50 or current_15m_ema50
        
        # 3) Evaluate signals using unified logic
        trade_intent = self._evaluate_signals(
            prev_15m_ema20, prev_15m_ema50,
            current_15m_ema20, current_15m_ema50,
            current_1h_ema50, current_1h_ema200,
            bar_15m['close'], timestamp
        )
        
        # 4) Update stored EMA state AFTER evaluation
        self._update_last_values(current_15m_ema20, current_15m_ema50, current_1h_ema50, current_1h_ema200)
        
        return trade_intent
        
    def on_historical_data(self, historical_data: Dict[str, pd.DataFrame]) -> Optional[TradeIntent]:
        """Process full historical data - LIVE MODE"""
        data_15m = historical_data.get('15m')
        data_1h = historical_data.get('1h')
        
        if data_15m is None or data_15m.empty or len(data_15m) < self.config.EMA_SLOW:
            return None
            
        # 1) Recalc EMAs over full rolling history
        data_15m_copy = data_15m.copy()
        data_15m_copy['ema20'] = data_15m_copy['close'].ewm(span=self.config.EMA_FAST).mean()
        data_15m_copy['ema50'] = data_15m_copy['close'].ewm(span=self.config.EMA_SLOW).mean()
        
        current_15m_ema20 = data_15m_copy['ema20'].iloc[-1]
        current_15m_ema50 = data_15m_copy['ema50'].iloc[-1]
        
        # Calculate 1h EMAs if available
        current_1h_ema50 = self.last_1h_ema50
        current_1h_ema200 = self.last_1h_ema200
        if data_1h is not None and not data_1h.empty and len(data_1h) >= self.config.EMA_TREND:
            data_1h_copy = data_1h.copy()
            data_1h_copy['ema50'] = data_1h_copy['close'].ewm(span=self.config.EMA_SLOW).mean()
            data_1h_copy['ema200'] = data_1h_copy['close'].ewm(span=self.config.EMA_TREND).mean()
            current_1h_ema50 = data_1h_copy['ema50'].iloc[-1]
            current_1h_ema200 = data_1h_copy['ema200'].iloc[-1]
            
        # 2) Cache previous EMAs from stored state - CRITICAL FIX
        prev_15m_ema20 = self.last_15m_ema20 or current_15m_ema20
        prev_15m_ema50 = self.last_15m_ema50 or current_15m_ema50
        
        # 3) Evaluate crossovers/exits/trend confirmations
        current_price = data_15m['close'].iloc[-1]
        current_timestamp = data_15m.index[-1]
        
        trade_intent = self._evaluate_signals(
            prev_15m_ema20, prev_15m_ema50,
            current_15m_ema20, current_15m_ema50,
            current_1h_ema50, current_1h_ema200,
            current_price, current_timestamp
        )
        
        # 4) Update stored EMA state AFTER evaluation
        self._update_last_values(current_15m_ema20, current_15m_ema50, current_1h_ema50, current_1h_ema200)
        
        return trade_intent
        
    def _evaluate_signals(self, prev_ema20, prev_ema50, curr_ema20, curr_ema50, 
                         curr_1h_ema50, curr_1h_ema200, price, timestamp) -> Optional[TradeIntent]:
        """Unified signal evaluation logic used by BOTH modes"""
        
        # Position aging
        if self.position_state.has_position:
            self.position_state.increment_bar_count()
            
        # Exit conditions first
        if self.position_state.has_position:
            # Timeout exit
            if self.position_state.entry_bar_count >= self.config.STOP_BARS:
                self.position_state.close_position()
                return TradeIntent('CLOSE', self.config.SYMBOL, self.config.QUANTITY, timestamp, reason="Timeout")
                
            # Opposite crossover exit
            if self.position_state.is_long and curr_ema20 < curr_ema50:
                self.position_state.close_position()
                return TradeIntent('CLOSE', self.config.SYMBOL, self.config.QUANTITY, timestamp, reason="Exit signal")
            elif self.position_state.is_short and curr_ema20 > curr_ema50:
                self.position_state.close_position()
                return TradeIntent('CLOSE', self.config.SYMBOL, self.config.QUANTITY, timestamp, reason="Exit signal")
                
        # Entry conditions
        if not self.position_state.has_position:
            # Long entry: prevEMA20 <= prevEMA50 AND currEMA20 > currEMA50 AND trend confirmation
            if (prev_ema20 <= prev_ema50 and curr_ema20 > curr_ema50 and 
                self._is_long_trend_confirmed(curr_1h_ema50, curr_1h_ema200)):
                
                self.position_state.open_long(price, timestamp, self.config.QUANTITY)
                return TradeIntent('BUY', self.config.SYMBOL, self.config.QUANTITY, timestamp, reason="Long crossover")
                
            # Short entry: prevEMA20 >= prevEMA50 AND currEMA20 < currEMA50 AND trend confirmation
            elif (prev_ema20 >= prev_ema50 and curr_ema20 < curr_ema50 and 
                  self._is_short_trend_confirmed(curr_1h_ema50, curr_1h_ema200)):
                
                self.position_state.open_short(price, timestamp, self.config.QUANTITY)
                return TradeIntent('SELL', self.config.SYMBOL, self.config.QUANTITY, timestamp, reason="Short crossover")
                
        return None
        
    def _is_long_trend_confirmed(self, ema50_1h: Optional[float], ema200_1h: Optional[float]) -> bool:
        """Check if long trend is confirmed on 1h timeframe"""
        if ema50_1h is None or ema200_1h is None:
            return True  # Allow trade if 1h data not available
        return ema50_1h > ema200_1h
        
    def _is_short_trend_confirmed(self, ema50_1h: Optional[float], ema200_1h: Optional[float]) -> bool:
        """Check if short trend is confirmed on 1h timeframe"""
        if ema50_1h is None or ema200_1h is None:
            return True  # Allow trade if 1h data not available
        return ema50_1h < ema200_1h
        
    def _update_ema(self, price: float, last_ema: Optional[float], period: int) -> float:
        """Update EMA with new price"""
        if last_ema is None:
            return price
        alpha = 2.0 / (period + 1)
        return alpha * price + (1 - alpha) * last_ema
        
    def _update_last_values(self, ema20_15m: float, ema50_15m: float, 
                           ema50_1h: Optional[float], ema200_1h: Optional[float]):
        """Update last EMA values"""
        self.last_15m_ema20 = ema20_15m
        self.last_15m_ema50 = ema50_15m
        if ema50_1h is not None:
            self.last_1h_ema50 = ema50_1h
        if ema200_1h is not None:
            self.last_1h_ema200 = ema200_1h