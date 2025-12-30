import pandas as pd
from datetime import datetime, timezone
from typing import Union

class TimeUtils:
    """Utility functions for time handling"""
    
    @staticmethod
    def to_utc(timestamp: Union[str, datetime, pd.Timestamp]) -> pd.Timestamp:
        """Convert timestamp to UTC"""
        if isinstance(timestamp, str):
            ts = pd.to_datetime(timestamp)
        elif isinstance(timestamp, datetime):
            ts = pd.Timestamp(timestamp)
        else:
            ts = timestamp
            
        if ts.tz is None:
            ts = ts.tz_localize('UTC')
        else:
            ts = ts.tz_convert('UTC')
            
        return ts
        
    @staticmethod
    def floor_to_timeframe(timestamp: pd.Timestamp, timeframe: str) -> pd.Timestamp:
        """Floor timestamp to timeframe boundary"""
        if timeframe == '15m':
            return timestamp.floor('15T')
        elif timeframe == '1h':
            return timestamp.floor('H')
        elif timeframe == '1d':
            return timestamp.floor('D')
        else:
            return timestamp
            
    @staticmethod
    def is_market_hours(timestamp: pd.Timestamp) -> bool:
        """Check if timestamp is during market hours (24/7 for crypto)"""
        return True  # Crypto markets are 24/7
        
    @staticmethod
    def get_next_bar_time(timestamp: pd.Timestamp, timeframe: str) -> pd.Timestamp:
        """Get next bar opening time"""
        current_bar = TimeUtils.floor_to_timeframe(timestamp, timeframe)
        
        if timeframe == '15m':
            return current_bar + pd.Timedelta(minutes=15)
        elif timeframe == '1h':
            return current_bar + pd.Timedelta(hours=1)
        elif timeframe == '1d':
            return current_bar + pd.Timedelta(days=1)
        else:
            return current_bar + pd.Timedelta(minutes=1)