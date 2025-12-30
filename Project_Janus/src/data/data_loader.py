import pandas as pd
import numpy as np
from typing import Dict, Iterator, Tuple
from datetime import datetime, timedelta

class DataLoader:
    """Provides historical market data for backtesting"""
    
    def __init__(self, symbol: str, start_date: str, end_date: str):
        self.symbol = symbol
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)
        self.data_15m = None
        self.data_1h = None
        
    def load_data(self) -> Dict[str, pd.DataFrame]:
        """Load historical data - generates synthetic data for demo"""
        self.data_15m = self._generate_synthetic_data('15T')
        self.data_1h = self._generate_synthetic_data('1H')
        
        return {
            '15m': self.data_15m,
            '1h': self.data_1h
        }
        
    def _generate_synthetic_data(self, freq: str) -> pd.DataFrame:
        """Generate synthetic OHLCV data with realistic price movements"""
        date_range = pd.date_range(start=self.start_date, end=self.end_date, freq=freq)
        
        # Generate realistic price movement with trends
        np.random.seed(42)  # For reproducible results
        returns = np.random.normal(0, 0.015, len(date_range))
        
        # Add some trending behavior
        trend = np.sin(np.arange(len(date_range)) * 0.01) * 0.005
        returns += trend
        
        # Starting price
        base_price = 50000.0
        prices = [base_price]
        
        for ret in returns[1:]:
            new_price = prices[-1] * (1 + ret)
            prices.append(max(new_price, 1000))  # Minimum price floor
            
        # Create OHLCV data
        data = []
        for i, (timestamp, price) in enumerate(zip(date_range, prices)):
            # Generate realistic OHLC from close price
            volatility = abs(np.random.normal(0, 0.008))
            high = price * (1 + volatility)
            low = price * (1 - volatility)
            open_price = prices[i-1] if i > 0 else price
            
            # Ensure OHLC relationships are valid
            high = max(high, open_price, price)
            low = min(low, open_price, price)
            
            volume = np.random.uniform(100, 1000)
            
            data.append({
                'timestamp': timestamp,
                'open': open_price,
                'high': high,
                'low': low,
                'close': price,
                'volume': volume
            })
            
        df = pd.DataFrame(data)
        df.set_index('timestamp', inplace=True)
        return df
        
    def get_bar_iterator(self) -> Iterator[Tuple[pd.Timestamp, Dict[str, pd.Series]]]:
        """Get iterator for bar-by-bar processing"""
        if self.data_15m is None or self.data_1h is None:
            raise ValueError("Data not loaded. Call load_data() first.")
            
        # Align timestamps - use 15m as primary timeframe
        for timestamp in self.data_15m.index:
            bar_data = {'15m': self.data_15m.loc[timestamp]}
            
            # Find corresponding 1h bar
            hour_timestamp = timestamp.floor('H')
            if hour_timestamp in self.data_1h.index:
                bar_data['1h'] = self.data_1h.loc[hour_timestamp]
                
            yield timestamp, bar_data