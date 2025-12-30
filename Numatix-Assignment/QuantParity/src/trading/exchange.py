"""
Binance API wrapper for data and order operations.
"""

from binance.client import Client
from binance.exceptions import BinanceAPIException
import pandas as pd
import time
import random
from abc import ABC, abstractmethod
from ..utils.logger import create_logger

class ExchangeBase(ABC):
    """Abstract base class for exchange implementations."""
    
    @abstractmethod
    def get_klines(self, symbol: str, interval: str, limit: int = 500) -> pd.DataFrame:
        pass
    
    @abstractmethod
    def place_order(self, symbol: str, side: str, quantity: float, price: float = None) -> dict:
        pass
    
    @abstractmethod
    def place_passive_limit_order(self, symbol: str, side: str, quantity: float) -> dict:
        pass

    @abstractmethod
    def fetch_account_info(self) -> dict:
        pass

class ExecutionSimulator:
    """Simulates realistic execution conditions."""
    
    def __init__(self, config):
        self.config = config
        self.logger = create_logger(__name__)
    
    def apply_slippage(self, price: float, side: str, atr: float = None) -> float:
        """Apply slippage based on configuration."""
        base_slippage_pct = self.config.slippage_bps / 10000  # Convert bps to percentage
        
        # Add volatility-based slippage if ATR available
        if atr and atr > 0:
            volatility_factor = min(self.config.volatility_slippage_multiplier, atr / price * 100)
            base_slippage_pct *= (1 + volatility_factor)
        
        # Add random component (±50% of base slippage)
        random_factor = random.uniform(0.5, 1.5)
        final_slippage_pct = base_slippage_pct * random_factor
        
        # Apply slippage in unfavorable direction
        if side.upper() == 'BUY':
            return price * (1 + final_slippage_pct)
        else:
            return price * (1 - final_slippage_pct)
    
    def apply_fees(self, quantity: float, price: float, is_maker: bool = False) -> float:
        """Calculate trading fees."""
        fee_bps = self.config.maker_fee_bps if is_maker else self.config.taker_fee_bps
        fee_rate = fee_bps / 10000
        return quantity * price * fee_rate
    
    def simulate_latency(self) -> None:
        """Simulate execution latency."""
        if self.config.latency_ms > 0:
            # Add random jitter (±50% of configured latency)
            actual_latency = self.config.latency_ms * random.uniform(0.5, 1.5)
            time.sleep(actual_latency / 1000)  # Convert to seconds
class BinanceExchange(ExchangeBase):
    """Binance implementation with execution realism."""
    
    def __init__(self, config):
        """Initialize Binance client with enhanced reliability."""
        self.config = config
        self.client = Client(
            api_key=config.api_key,
            api_secret=config.api_secret,
            testnet=True
        )
        self.logger = create_logger(__name__)
        self.execution_sim = ExecutionSimulator(config)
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
    
    def place_order(self, symbol: str, side: str, quantity: float, price: float = None, atr: float = None) -> dict:
        """Place order with execution realism (slippage, fees, latency)."""
        # Simulate latency
        self.execution_sim.simulate_latency()
        
        # Normalize quantity
        normalized_qty = self._normalize_quantity(symbol, quantity)
        
        # Get current price for slippage calculation
        if price is None:
            try:
                ticker = self.client.get_symbol_ticker(symbol=symbol)
                price = float(ticker['price'])
            except Exception as e:
                self.logger.error(f"Error getting price for {symbol}: {e}")
                return {}
        
        # Apply slippage
        execution_price = self.execution_sim.apply_slippage(price, side, atr)
        
        # Check minimum notional with slipped price
        if not self._check_min_notional(symbol, normalized_qty, execution_price):
            self.logger.warning(f"Order below minimum notional: {normalized_qty * execution_price}")
            return {}
        
        # Dry run mode - simulate order without execution
        if self.config.dry_run_mode:
            fees = self.execution_sim.apply_fees(normalized_qty, execution_price, is_maker=False)
            simulated_order = {
                'symbol': symbol,
                'side': side,
                'quantity': str(normalized_qty),
                'price': str(execution_price),
                'fees': fees,
                'status': 'FILLED',
                'orderId': random.randint(1000000, 9999999),
                'transactTime': int(time.time() * 1000),
                'dry_run': True
            }
            self.logger.info(f"DRY RUN - Order simulated: {simulated_order}")
            return simulated_order
        
        # Retry logic with exponential backoff
        for attempt in range(self.config.max_order_retries):
            try:
                order = self.client.order_market(
                    symbol=symbol,
                    side=side,
                    quantity=normalized_qty
                )
                
                # Add execution realism data to order response
                if order:
                    order['execution_price'] = execution_price
                    order['slippage_bps'] = abs(execution_price - price) / price * 10000
                    order['fees'] = self.execution_sim.apply_fees(normalized_qty, execution_price)
                
                self.logger.info(f"Order executed: {order}")
                return order
            
            except BinanceAPIException as e:
                self.logger.error(f"Order attempt {attempt + 1} failed: {e}")
                if attempt < self.config.max_order_retries - 1:
                    backoff_time = self.config.network_retry_backoff_seconds * (2 ** attempt)
                    time.sleep(backoff_time)
                else:
                    self.logger.error(f"All order attempts failed for {symbol}")
                    return {}
        
        return {}

    def place_passive_limit_order(self, symbol: str, side: str, quantity: float) -> dict:
        """Place a passive limit order at the bid/ask edge."""
        self.execution_sim.simulate_latency()

        try:
            ticker = self.client.get_orderbook_ticker(symbol=symbol)
            if side.upper() == 'BUY':
                price = float(ticker['bidPrice'])
            else: # SELL
                price = float(ticker['askPrice'])
        except Exception as e:
            self.logger.error(f"Error getting order book for {symbol}: {e}")
            return {}

        normalized_qty = self._normalize_quantity(symbol, quantity)
        normalized_price = self._normalize_price(symbol, price)

        if not self._check_min_notional(symbol, normalized_qty, normalized_price):
            self.logger.warning(f"Passive order below minimum notional.")
            return {}

        if self.config.dry_run_mode:
            fees = self.execution_sim.apply_fees(normalized_qty, normalized_price, is_maker=True)
            return {
                'symbol': symbol, 'side': side, 'quantity': str(normalized_qty),
                'price': str(normalized_price), 'fees': fees, 'status': 'NEW',
                'orderId': random.randint(1000000, 9999999), 'dry_run': True
            }

        for attempt in range(self.config.max_order_retries):
            try:
                order = self.client.order_limit(
                    symbol=symbol, side=side, quantity=normalized_qty, 
                    price=f'{normalized_price:.8f}', timeInForce='GTC'
                )
                order['fees'] = self.execution_sim.apply_fees(normalized_qty, normalized_price, is_maker=True)
                self.logger.info(f"Passive limit order placed: {order}")
                return order
            except BinanceAPIException as e:
                self.logger.error(f"Passive order attempt {attempt+1} failed: {e}")
                if attempt < self.config.max_order_retries - 1:
                    time.sleep(self.config.network_retry_backoff_seconds * (2 ** attempt))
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
class ExchangeFactory:
    """Factory for creating exchange instances."""
    
    @staticmethod
    def create_exchange(config):
        """Create exchange instance based on configuration."""
        exchange_name = config.exchange_name.lower()
        
        if exchange_name == 'binance':
            return BinanceExchange(config)
        elif exchange_name == 'bybit':
            # Placeholder for future Bybit implementation
            raise NotImplementedError("Bybit exchange not yet implemented")
        elif exchange_name == 'coinbase':
            # Placeholder for future Coinbase implementation
            raise NotImplementedError("Coinbase exchange not yet implemented")
        else:
            raise ValueError(f"Unsupported exchange: {exchange_name}")

# Backward compatibility alias
Exchange = BinanceExchange