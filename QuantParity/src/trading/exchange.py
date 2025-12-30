"""
Binance API wrapper for data and order operations.
"""

from binance.client import Client
from binance.exceptions import BinanceAPIException
import pandas as pd
import time
from ..utils.logger import create_logger

class Exchange:
    """Binance API wrapper for trading operations."""
    
    def __init__(self, config):
        """Initialize Binance client with enhanced reliability."""
        self.config = config
        self.client = Client(
            api_key=config.api_key,
            api_secret=config.api_secret,
            testnet=True
        )
        self.logger = create_logger(__name__)
        self._get_exchange_info()
    
    def get_klines(self, symbol: str, interval: str, limit: int = 500) -> pd.DataFrame:
        """Fetch klines data from Binance."""
        try:
            klines = self.client.get_klines(
                symbol=symbol,
                interval=interval,
                limit=limit
            )
            
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignore'
            ])
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)
            
            return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].set_index('timestamp')
        
        except BinanceAPIException as e:
            self.logger.error(f"Error fetching klines: {e}")
            return pd.DataFrame()
    
    def place_order(self, symbol: str, side: str, quantity: float, price: float = None) -> dict:
        """Place order with normalization and retry logic."""
        # Normalize quantity
        normalized_qty = self._normalize_quantity(symbol, quantity)
        
        # For market orders, get current price for notional check
        if price is None:
            try:
                ticker = self.client.get_symbol_ticker(symbol=symbol)
                price = float(ticker['price'])
            except Exception as e:
                self.logger.error(f"Error getting price for {symbol}: {e}")
                return {}
        
        # Check minimum notional
        if not self._check_min_notional(symbol, normalized_qty, price):
            self.logger.warning(f"Order below minimum notional: {normalized_qty * price}")
            return {}
        
        # Retry logic
        for attempt in range(self.config.max_order_retries):
            try:
                order = self.client.order_market(
                    symbol=symbol,
                    side=side,
                    quantity=normalized_qty
                )
                self.logger.info(f"Order placed successfully: {order}")
                return order
            
            except BinanceAPIException as e:
                self.logger.error(f"Order attempt {attempt + 1} failed: {e}")
                if attempt < self.config.max_order_retries - 1:
                    time.sleep(self.config.network_retry_backoff_seconds)
                else:
                    self.logger.error(f"All order attempts failed for {symbol}")
                    return {}
        
        return {}
    
    def fetch_account_info(self) -> dict:
        """Fetch account information with retry logic."""
        for attempt in range(self.config.max_order_retries):
            try:
                account = self.client.get_account()
                return account
            
            except BinanceAPIException as e:
                self.logger.error(f"Account info attempt {attempt + 1} failed: {e}")
                if attempt < self.config.max_order_retries - 1:
                    time.sleep(self.config.network_retry_backoff_seconds)
                else:
                    self.logger.error("All account info attempts failed")
                    return {}
        
        return {}
        
    def _get_exchange_info(self) -> None:
        """Get exchange info for order normalization."""
        try:
            info = self.client.get_exchange_info()
            self.symbol_info = {}
            for symbol_data in info['symbols']:
                symbol = symbol_data['symbol']
                filters = {f['filterType']: f for f in symbol_data['filters']}
                self.symbol_info[symbol] = {
                    'tick_size': float(filters.get('PRICE_FILTER', {}).get('tickSize', '0.01')),
                    'step_size': float(filters.get('LOT_SIZE', {}).get('stepSize', '0.001')),
                    'min_notional': float(filters.get('MIN_NOTIONAL', {}).get('minNotional', '10'))
                }
        except Exception as e:
            self.logger.error(f"Error getting exchange info: {e}")
            self.symbol_info = {}
    
    def _normalize_price(self, symbol: str, price: float) -> float:
        """Normalize price to exchange tick size."""
        if symbol not in self.symbol_info:
            return price
        tick_size = self.symbol_info[symbol]['tick_size']
        return round(price / tick_size) * tick_size
    
    def _normalize_quantity(self, symbol: str, quantity: float) -> float:
        """Normalize quantity to exchange step size."""
        if symbol not in self.symbol_info:
            return quantity
        step_size = self.symbol_info[symbol]['step_size']
        return round(quantity / step_size) * step_size
    
    def _check_min_notional(self, symbol: str, quantity: float, price: float) -> bool:
        """Check if order meets minimum notional requirement."""
        if symbol not in self.symbol_info:
            return quantity * price >= self.config.min_notional_usd
        min_notional = self.symbol_info[symbol]['min_notional']
        return quantity * price >= min_notional