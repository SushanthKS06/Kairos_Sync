import requests
import pandas as pd
import time
from typing import Dict, Optional
from datetime import datetime, timedelta

class LiveBinanceFeed:
    """Live market data feed from Binance with rolling historical buffers"""
    
    def __init__(self, symbol: str, base_url: str = "https://testnet.binance.vision"):
        self.symbol = symbol
        self.base_url = base_url
        self.last_15m_timestamp = None
        self.last_1h_timestamp = None
        
        # Rolling historical buffers
        self.historical_15m = pd.DataFrame()
        self.historical_1h = pd.DataFrame()
        self.initialized = False
        
    def initialize_historical_data(self, lookback_days: int = 30):
        """Load historical data for EMA calculation"""
        print(f"Loading {lookback_days} days of historical data...")
        
        # Load 15m data
        self.historical_15m = self._fetch_historical_klines('15m', lookback_days)
        print(f"Loaded {len(self.historical_15m)} 15m bars")
        
        # Load 1h data  
        self.historical_1h = self._fetch_historical_klines('1h', lookback_days)
        print(f"Loaded {len(self.historical_1h)} 1h bars")
        
        self.initialized = True
        
    def _fetch_historical_klines(self, interval: str, lookback_days: int) -> pd.DataFrame:
        """Fetch historical klines from Binance"""
        try:
            url = f"{self.base_url}/api/v3/klines"
            
            # Calculate how many bars we need
            if interval == '15m':
                limit = min(1000, lookback_days * 96)  # 96 bars per day for 15m
            else:  # 1h
                limit = min(1000, lookback_days * 24)  # 24 bars per day for 1h
                
            params = {
                'symbol': self.symbol,
                'interval': interval,
                'limit': limit
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            klines = response.json()
            
            # Convert to DataFrame
            data = []
            for kline in klines:
                timestamp = pd.to_datetime(kline[0], unit='ms')
                data.append({
                    'timestamp': timestamp,
                    'open': float(kline[1]),
                    'high': float(kline[2]),
                    'low': float(kline[3]),
                    'close': float(kline[4]),
                    'volume': float(kline[5])
                })
                
            df = pd.DataFrame(data)
            if not df.empty:
                df.set_index('timestamp', inplace=True)
                
            return df
            
        except Exception as e:
            print(f"Error fetching historical {interval} data: {e}")
            return pd.DataFrame()
            
    def get_rolling_data(self) -> Dict[str, pd.DataFrame]:
        """Get complete rolling historical data"""
        if not self.initialized:
            self.initialize_historical_data()
            
        # Update with latest bars
        self._update_rolling_buffers()
        
        return {
            '15m': self.historical_15m.copy(),
            '1h': self.historical_1h.copy()
        }
        
    def _update_rolling_buffers(self):
        """Update rolling buffers with new bars"""
        # Get latest 15m bar
        latest_15m = self._get_latest_kline('15m')
        if latest_15m is not None:
            new_timestamp = latest_15m.name
            
            # Only add if it's a new bar (timestamp is greater than last)
            if self.historical_15m.empty or new_timestamp > self.historical_15m.index[-1]:
                # Convert Series to DataFrame row
                new_row = pd.DataFrame([latest_15m], index=[new_timestamp])
                self.historical_15m = pd.concat([self.historical_15m, new_row])
                
                # Sort by timestamp to ensure chronological order
                self.historical_15m = self.historical_15m.sort_index()
                
                # Keep only last 1000 bars to manage memory
                if len(self.historical_15m) > 1000:
                    self.historical_15m = self.historical_15m.tail(1000)
                    
                print(f"Added new 15m bar: {new_timestamp}")
                
        # Get latest 1h bar
        latest_1h = self._get_latest_kline('1h')
        if latest_1h is not None:
            new_timestamp = latest_1h.name
            
            # Only add if it's a new bar (timestamp is greater than last)
            if self.historical_1h.empty or new_timestamp > self.historical_1h.index[-1]:
                # Convert Series to DataFrame row
                new_row = pd.DataFrame([latest_1h], index=[new_timestamp])
                self.historical_1h = pd.concat([self.historical_1h, new_row])
                
                # Sort by timestamp to ensure chronological order
                self.historical_1h = self.historical_1h.sort_index()
                
                # Keep only last 500 bars to manage memory
                if len(self.historical_1h) > 500:
                    self.historical_1h = self.historical_1h.tail(500)
                    
                print(f"Added new 1h bar: {new_timestamp}")
        
    def get_current_bars(self) -> Dict[str, pd.Series]:
        """Get current market data bars"""
        bars = {}
        
        # Get 15m bar
        bar_15m = self._get_latest_kline('15m')
        if bar_15m is not None:
            bars['15m'] = bar_15m
            
        # Get 1h bar
        bar_1h = self._get_latest_kline('1h')
        if bar_1h is not None:
            bars['1h'] = bar_1h
            
        return bars
        
    def _get_latest_kline(self, interval: str) -> Optional[pd.Series]:
        """Get latest kline data from Binance"""
        try:
            url = f"{self.base_url}/api/v3/klines"
            params = {
                'symbol': self.symbol,
                'interval': interval,
                'limit': 2  # Get last 2 to ensure we have a complete bar
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            klines = response.json()
            if len(klines) < 2:
                return None
                
            # Use the second-to-last bar (completed bar)
            kline = klines[-2]
            
            timestamp = pd.to_datetime(kline[0], unit='ms')
            
            return pd.Series({
                'open': float(kline[1]),
                'high': float(kline[2]),
                'low': float(kline[3]),
                'close': float(kline[4]),
                'volume': float(kline[5])
            }, name=timestamp)
            
        except Exception as e:
            print(f"Error fetching {interval} kline: {e}")
            return None
            
    def wait_for_new_bar(self, interval: str = '15m') -> bool:
        """Wait for a new bar to complete"""
        print(f"Waiting for new {interval} bar...")
        
        # For demo purposes, don't wait - just return True
        # In production, you'd implement proper bar timing
        return True