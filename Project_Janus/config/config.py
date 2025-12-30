import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Binance API
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '')
    BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY', '')
    BINANCE_TESTNET_URL = os.getenv('BINANCE_TESTNET_URL', 'https://testnet.binance.vision')
    
    # Trading parameters
    SYMBOL = os.getenv('SYMBOL', 'BTCUSDT')
    QUANTITY = float(os.getenv('QUANTITY', '0.001'))
    
    # Strategy parameters
    EMA_FAST = 20
    EMA_SLOW = 50
    EMA_TREND = 200
    STOP_BARS = 10
    
    # File paths
    BACKTEST_TRADES_FILE = 'data/backtest_trades.csv'
    LIVE_TRADES_FILE = 'data/live_trades.csv'