"""
Live trading execution engine.
"""

import time
import csv
import pandas as pd
from datetime import datetime
from .exchange import Exchange
from ..utils.logger import create_logger

class LiveExecutionEngine:
    """Live trading execution engine with identical strategy logic."""
    
    def __init__(self, strategy, config):
        """Initialize live execution engine with enhanced monitoring."""
        self.strategy = strategy
        self.config = config
        self.exchange = Exchange(config)
        self.logger = create_logger(__name__)
        self.position = None
        self.trades = []
        self.cycle_count = 0
        self.last_candle_times = {'15m': None, '1h': None}
    
    def run(self) -> None:
        """Run continuous trading loop with enhanced reliability."""
        self.logger.info("Starting live trading execution")
        
        while True:
            try:
                start_time = time.time()
                self.cycle_count += 1
                
                # Fetch latest data
                df_15m = self.exchange.get_klines(self.config.symbol, '15m', 100)
                df_1h = self.exchange.get_klines(self.config.symbol, '1h', 100)
                
                if df_15m.empty or df_1h.empty:
                    self.logger.warning("No data received, retrying...")
                    time.sleep(60)
                    continue
                
                # Check for timestamp drift
                self._check_timestamp_drift(df_15m, df_1h)
                
                # Prepare data using strategy
                data = self.strategy.prepare_data(df_15m, df_1h)
                
                if data.empty:
                    self.logger.warning("No synchronized data available")
                    time.sleep(60)
                    continue
                
                # Generate signal
                signal = self.strategy.generate_signal()
                current_price = data.iloc[-1]['close']
                timestamp = datetime.now()
                
                # Get account info for equity
                account = self.exchange.fetch_account_info()
                if not account:
                    self.logger.error("Failed to fetch account info")
                    time.sleep(60)
                    continue
                
                equity = float([b['free'] for b in account['balances'] if b['asset'] == 'USDT'][0])
                
                # Update trailing stop if in position
                if self.position:
                    self.strategy.trailing_stop = self.strategy.update_trailing_stop(
                        current_price, self.position['direction']
                    )
                    
                    # Check trailing stop
                    if self._check_trailing_stop(current_price):
                        self._close_position(current_price, timestamp, equity, "Trailing stop")
                
                # Close existing position
                if self.position and (signal != self.position['direction'] or signal == 'HOLD'):
                    self._close_position(current_price, timestamp, equity, "Signal change")
                
                # Open new position
                if signal in ['LONG', 'SHORT'] and self.position is None:
                    self._open_position(signal, current_price, timestamp, equity)
                
                # Log execution time
                execution_time = time.time() - start_time
                self.logger.info(f"Cycle {self.cycle_count}: Signal={signal}, Price={current_price:.2f}, "
                               f"Equity={equity:.2f}, Execution_time={execution_time:.2f}s")
                
                # Heartbeat log every 10 cycles
                if self.cycle_count % 10 == 0:
                    self.logger.info(f"Heartbeat: {self.cycle_count} cycles completed, "
                                   f"Position: {self.position is not None}")
                
                # Wait before next iteration
                time.sleep(900)  # 15 minutes
                
            except Exception as e:
                self.logger.error(f"Error in trading loop: {e}")
                time.sleep(60)
    
    def _open_position(self, direction: str, price: float, timestamp: datetime, equity: float) -> None:
        """Open new position with enhanced order handling."""
        size = self.strategy.compute_position_size(equity)
        if size <= 0:
            self.logger.info(f"Position size too small or risk limits exceeded: {size}")
            return
        
        stop_loss, take_profit = self.strategy.compute_stop_loss_tp(price, direction)
        
        # Place order with current price for notional check
        side = 'BUY' if direction == 'LONG' else 'SELL'
        order = self.exchange.place_order(self.config.symbol, side, size, price)
        
        if order:
            # Initialize trailing stop
            self.strategy.trailing_stop = self.strategy.update_trailing_stop(price, direction)
            
            self.position = {
                'direction': direction,
                'entry_price': price,
                'entry_time': timestamp,
                'size': size,
                'stop_loss': stop_loss,
                'take_profit': take_profit
            }
            self.logger.info(f"Opened {direction} position: size={size:.4f}, price={price:.2f}, "
                           f"trailing_stop={self.strategy.trailing_stop:.2f}")
    
    def _close_position(self, price: float, timestamp: datetime, equity: float, reason: str = "Signal") -> None:
        """Close existing position with enhanced logging."""
        if not self.position:
            return
        
        # Place closing order
        side = 'SELL' if self.position['direction'] == 'LONG' else 'BUY'
        order = self.exchange.place_order(self.config.symbol, side, self.position['size'], price)
        
        if order:
            pnl = self._calculate_pnl(self.position, price)
            holding_time = (timestamp - self.position['entry_time']).total_seconds() / 3600
            
            # Update strategy with trade result
            self.strategy.update_trade_result(pnl)
            
            trade = {
                'timestamp': timestamp,
                'direction': self.position['direction'],
                'position_size': self.position['size'],
                'entry_price': self.position['entry_price'],
                'exit_price': price,
                'pnl': pnl,
                'holding_time': holding_time,
                'metadata': f"equity={equity:.2f},reason={reason}"
            }
            
            self.trades.append(trade)
            self._save_trade(trade)
            
            self.logger.info(f"Closed position ({reason}): PnL={pnl:.2f}, holding_time={holding_time:.2f}h")
            self.position = None
            self.strategy.trailing_stop = None
    
    def _check_trailing_stop(self, current_price: float) -> bool:
        """Check if trailing stop should be triggered."""
        if not self.position or self.strategy.trailing_stop is None:
            return False
        
        if self.position['direction'] == 'LONG':
            return current_price <= self.strategy.trailing_stop
        else:  # SHORT
            return current_price >= self.strategy.trailing_stop
    
    def _check_timestamp_drift(self, df_15m: pd.DataFrame, df_1h: pd.DataFrame) -> None:
        """Check for timestamp drift between timeframes."""
        if df_15m.empty or df_1h.empty:
            return
        
        latest_15m = df_15m.index[-1]
        latest_1h = df_1h.index[-1]
        
        # Check if we have new data
        if self.last_candle_times['15m'] and latest_15m <= self.last_candle_times['15m']:
            self.logger.warning("No new 15m candle data")
        
        if self.last_candle_times['1h'] and latest_1h <= self.last_candle_times['1h']:
            self.logger.warning("No new 1h candle data")
        
        # Check for significant drift (more than 1 hour)
        time_diff = abs((latest_15m - latest_1h).total_seconds())
        if time_diff > 3600:  # 1 hour
            self.logger.warning(f"Timestamp drift detected: {time_diff}s between timeframes")
        
        self.last_candle_times['15m'] = latest_15m
        self.last_candle_times['1h'] = latest_1h
    
    def _calculate_pnl(self, position: dict, exit_price: float) -> float:
        """Calculate PnL for position."""
        if position['direction'] == 'LONG':
            return position['size'] * (exit_price - position['entry_price'])
        else:
            return position['size'] * (position['entry_price'] - exit_price)
    
    def _save_trade(self, trade: dict) -> None:
        """Save trade to CSV file."""
        file_exists = False
        try:
            with open('data/live_trades.csv', 'r'):
                file_exists = True
        except FileNotFoundError:
            pass
        
        with open('data/live_trades.csv', 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp', 'direction', 'position_size', 'entry_price',
                'exit_price', 'pnl', 'holding_time', 'metadata'
            ])
            if not file_exists:
                writer.writeheader()
            writer.writerow(trade)