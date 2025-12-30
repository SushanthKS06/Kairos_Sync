"""
Data handling utilities for fetching and synchronizing OHLCV data.
"""

import pandas as pd
import requests
from datetime import datetime
from typing import Optional

def fetch_historical(symbol: str, interval: str, start: str, end: str, limit: Optional[int] = None) -> pd.DataFrame:
    """Fetch historical OHLCV data from Binance API."""
    start_ts = int(datetime.strptime(start, '%Y-%m-%d').timestamp() * 1000)
    end_ts = int(datetime.strptime(end, '%Y-%m-%d').timestamp() * 1000)
    
    url = "https://api.binance.com/api/v3/klines"
    params = {
        'symbol': symbol,
        'interval': interval,
        'startTime': start_ts,
        'endTime': end_ts,
        'limit': limit or 1000
    }
    
    response = requests.get(url, params=params)
    data = response.json()
    
    df = pd.DataFrame(data, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'trades', 'taker_buy_base',
        'taker_buy_quote', 'ignore'
    ])
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].set_index('timestamp')

def fetch_latest(symbol: str, interval: str, limit: int = 500) -> pd.DataFrame:
    """Fetch latest OHLCV data from Binance API."""
    url = "https://api.binance.com/api/v3/klines"
    params = {
        'symbol': symbol,
        'interval': interval,
        'limit': limit
    }
    
    response = requests.get(url, params=params)
    data = response.json()
    
    df = pd.DataFrame(data, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'trades', 'taker_buy_base',
        'taker_buy_quote', 'ignore'
    ])
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = df[col].astype(float)
    
    return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].set_index('timestamp')

def synchronize_multi_tf(df_15m: pd.DataFrame, df_1h: pd.DataFrame) -> pd.DataFrame:
    """Synchronize 15m and 1h dataframes ensuring each 15m sample has 1h context."""
    df_1h_resampled = df_1h.reindex(df_15m.index, method='ffill')
    
    result = df_15m.copy()
    for col in df_1h.columns:
        result[f'{col}_1h'] = df_1h_resampled[col]
    
    return result.dropna()