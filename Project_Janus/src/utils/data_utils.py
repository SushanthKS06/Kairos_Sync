import pandas as pd
import numpy as np
from typing import Dict, List

class DataUtils:
    """Utility functions for data processing"""
    
    @staticmethod
    def align_timeframes(data_15m: pd.DataFrame, data_1h: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Align different timeframe data"""
        # Ensure both dataframes have datetime index
        if not isinstance(data_15m.index, pd.DatetimeIndex):
            data_15m.index = pd.to_datetime(data_15m.index)
        if not isinstance(data_1h.index, pd.DatetimeIndex):
            data_1h.index = pd.to_datetime(data_1h.index)
            
        # Find common time range
        start_time = max(data_15m.index.min(), data_1h.index.min())
        end_time = min(data_15m.index.max(), data_1h.index.max())
        
        # Filter to common range
        data_15m_aligned = data_15m[start_time:end_time]
        data_1h_aligned = data_1h[start_time:end_time]
        
        return {
            '15m': data_15m_aligned,
            '1h': data_1h_aligned
        }
        
    @staticmethod
    def calculate_ema(prices: pd.Series, period: int) -> pd.Series:
        """Calculate Exponential Moving Average"""
        return prices.ewm(span=period).mean()
        
    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Average True Range"""
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return true_range.rolling(window=period).mean()
        
    @staticmethod
    def validate_ohlc(df: pd.DataFrame) -> bool:
        """Validate OHLC data integrity"""
        if not all(col in df.columns for col in ['open', 'high', 'low', 'close']):
            return False
            
        # Check OHLC relationships
        valid_high = (df['high'] >= df['open']) & (df['high'] >= df['close'])
        valid_low = (df['low'] <= df['open']) & (df['low'] <= df['close'])
        
        return valid_high.all() and valid_low.all()