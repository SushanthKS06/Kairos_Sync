"""
Test strategy logic without API keys.
"""

import pandas as pd
import numpy as np
from src.strategy.multi_tf import MultiTimeframeStrategy
from config.config import Config
import os

def create_sample_data():
    """Create sample OHLCV data for testing."""
    dates = pd.date_range('2023-01-01', periods=1000, freq='15min')
    
    # Generate realistic price data
    np.random.seed(42)
    price = 30000
    prices = [price]
    
    for _ in range(999):
        change = np.random.normal(0, 0.002)
        price *= (1 + change)
        prices.append(price)
    
    df_15m = pd.DataFrame({
        'open': prices,
        'high': [p * (1 + abs(np.random.normal(0, 0.001))) for p in prices],
        'low': [p * (1 - abs(np.random.normal(0, 0.001))) for p in prices],
        'close': prices,
        'volume': np.random.uniform(100, 1000, 1000)
    }, index=dates)
    
    # Create 1h data by resampling
    df_1h = df_15m.resample('1h').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna()
    
    return df_15m, df_1h

def main():
    # Set dummy environment variables
    os.environ['BINANCE_API_KEY'] = 'dummy'
    os.environ['BINANCE_SECRET_KEY'] = 'dummy'
    
    # Initialize strategy
    config = Config()
    strategy = MultiTimeframeStrategy(config)
    
    # Create sample data
    df_15m, df_1h = create_sample_data()
    
    # Test strategy
    print("Testing strategy with sample data...")
    data = strategy.prepare_data(df_15m, df_1h)
    print(f"Prepared data shape: {data.shape}")
    
    # Generate signals for last 10 periods
    signals = []
    for i in range(-10, 0):
        strategy.current_data = data.iloc[:len(data)+i]
        signal = strategy.generate_signal()
        signals.append(signal)
        print(f"Period {i}: Signal = {signal}")
    
    print(f"\nSignal distribution: {pd.Series(signals).value_counts().to_dict()}")
    print("Strategy test completed successfully!")

if __name__ == "__main__":
    main()