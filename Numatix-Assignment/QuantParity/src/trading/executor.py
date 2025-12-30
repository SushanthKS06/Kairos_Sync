"""
Live trading execution engine.
"""

import time
import csv
import pandas as pd
from datetime import datetime
from .exchange import ExchangeFactory
from ..utils.logger import create_logger

class LiveExecutionEngine:
    """Live trading execution engine with identical strategy logic."""
    
    def __init__(self, strategy, config):
        """Initialize live execution engine with enhanced monitoring."""
        self.strategy = strategy
        self.config = config
        self.exchange = ExchangeFactory.create_exchange(config)
        self.logger = create_logger(__name__)
        self.position = None
        self.trades = []
        self.cycle_count = 0
        self.last_candle_times = {'15m': None, '1h': None}
        self.total_fees_paid = 0
        self.total_slippage_cost = 0
        self.execution_metrics = {'avg_latency': 0, 'failed_orders': 0}
        # New metrics
        self.trades_blocked_slippage = 0
        self.total_passive_saves = 0
    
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
                
                # Update strategy time tracking
                if self.cycle_count > 1:
                    elapsed_hours = 0.25  # 15 minutes
                    self.strategy.update_time_tracking(elapsed_hours)
                
                # Generate signal
                signal = self.strategy.generate_signal()
                current_price = data.iloc[-1]['close']
                current_atr = data.iloc[-1]['atr'] if 'atr' in data.columns else None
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
                    self._open_position(signal, current_price, timestamp, equity, current_atr)
                
                # Get risk metrics for monitoring
                risk_metrics = self.strategy.get_risk_metrics()
                
                # Log execution time and comprehensive status
                execution_time = time.time() - start_time
                self.logger.info(f"Cycle {self.cycle_count}: Signal={signal}, Price={current_price:.2f}, "
                               f"Equity={equity:.2f}, Execution_time={execution_time:.2f}s, "
                               f"DD={risk_metrics['current_drawdown']:.2%}, "
                               f"Exposure={risk_metrics['exposure_ratio']:.2%}")
                
                # Enhanced heartbeat log every 10 cycles
                if self.cycle_count % 10 == 0:
                    self.logger.info(f"Heartbeat: {self.cycle_count} cycles completed, "
                                   f"Position: {self.position is not None}, "
                                   f"Total_fees: ${self.total_fees_paid:.2f}, "
                                   f"Total_slippage: ${self.total_slippage_cost:.2f}, "
                                   f"Failed_orders: {self.execution_metrics['failed_orders']}")
                
                # Wait before next iteration
                time.sleep(900)  # 15 minutes
                
            except Exception as e:
                self.logger.error(f"Error in trading loop: {e}")
                time.sleep(60)
    
    def _open_position(self, direction: str, price: float, timestamp: datetime, equity: float, atr: float = None) -> None:
        """Open new position with enhanced order handling and execution realism."""
        size = self.strategy.compute_position_size(equity, timestamp)
        if size <= 0:
            self.logger.info(f"Position size too small or risk limits exceeded: {size}")
            return
        
        # SLIPPAGECUT: Adaptive slippage rejection
        if atr and price > 0:
            expected_slippage_bps = self.config.slippage_bps + (atr / price * 10000 * self.config.volatility_slippage_multiplier)
            if expected_slippage_bps > self.config.slippage_cut_threshold_bps:
                self.logger.warning(f"Trade blocked by SLIPPAGECUT. Expected slippage {expected_slippage_bps:.2f} bps > threshold {self.config.slippage_cut_threshold_bps:.2f} bps.")
                self.trades_blocked_slippage += 1
                return

        stop_loss, take_profit = self.strategy.compute_stop_loss_tp(price, direction)
        side = 'BUY' if direction == 'LONG' else 'SELL'
        
        order = None
        is_maker = False
        if self.config.maker_only_mode:
            # LIMITMAKER: Use passive limit orders
            is_maker = True
            order = self.exchange.place_passive_limit_order(self.config.symbol, side, size)
            if order and order.get('status') == 'NEW':
                 self.logger.warning("Passive order placed. Assuming fill at limit price for position tracking.")
        else:
            # Standard market order
            order = self.exchange.place_order(self.config.symbol, side, size, price, atr)

        if order:
            # Track execution costs
            if 'fees' in order:
                self.total_fees_paid += order['fees']
            
            actual_entry_price = float(order.get('price', price))

            if not is_maker and 'slippage_bps' in order:
                slippage_cost = (order['slippage_bps'] / 10000) * size * actual_entry_price
                self.total_slippage_cost += slippage_cost
            
            if is_maker:
                # Estimate passive savings vs market order
                market_exec_price = self.exchange.execution_sim.apply_slippage(price, side, atr)
                slippage_avoided = abs(market_exec_price - actual_entry_price) * size
                taker_fees = self.exchange.execution_sim.apply_fees(size, price, is_maker=False)
                maker_fees = order.get('fees', 0)
                fee_savings = taker_fees - maker_fees
                self.total_passive_saves += slippage_avoided + fee_savings

            self.strategy.trailing_stop = self.strategy.update_trailing_stop(actual_entry_price, direction)
            
            self.position = {
                'direction': direction,
                'entry_price': actual_entry_price,
                'entry_time': timestamp,
                'size': size,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'order_id': order.get('orderId', 'unknown'),
                'is_maker': is_maker
            }
            
            log_price = float(order.get('price', price))
            self.logger.info(f"Opened {direction} position: size={size:.4f}, "
                           f"entry_price={log_price:.2f}, "
                           f"trailing_stop={self.strategy.trailing_stop:.2f}, "
                           f"fees=${order.get('fees', 0):.2f}, "
                           f"slippage={order.get('slippage_bps', 0):.1f}bps")
        else:
            self.execution_metrics['failed_orders'] += 1
            self.logger.error(f"Failed to open {direction} position")
    
    def _close_position(self, price: float, timestamp: datetime, equity: float, reason: str = "Signal") -> None:
        """Close existing position with enhanced logging."""
        if not self.position:
            return
        
        # Place closing order with ATR for slippage
        side = 'SELL' if self.position['direction'] == 'LONG' else 'BUY'
        current_atr = None
        if hasattr(self.strategy, 'current_data') and self.strategy.current_data is not None:
            if len(self.strategy.current_data) > 0 and 'atr' in self.strategy.current_data.columns:
                current_atr = self.strategy.current_data.iloc[-1]['atr']
        
        order = self.exchange.place_order(self.config.symbol, side, self.position['size'], price, current_atr)
        
        if order:
            # Track execution costs
            if 'fees' in order:
                self.total_fees_paid += order['fees']
            if 'slippage_bps' in order:
                slippage_cost = (order['slippage_bps'] / 10000) * self.position['size'] * price
                self.total_slippage_cost += slippage_cost
            
            # Use execution price if available
            actual_exit_price = order.get('execution_price', price)
            pnl = self._calculate_pnl(self.position, actual_exit_price)
            
            # Subtract fees from PnL
            net_pnl = pnl - order.get('fees', 0)
            
            holding_time = (timestamp - self.position['entry_time']).total_seconds() / 3600
            
            # Update strategy with trade result
            self.strategy.update_trade_result(net_pnl, holding_time, timestamp)
            
            trade = {
                'timestamp': timestamp,
                'direction': self.position['direction'],
                'position_size': self.position['size'],
                'entry_price': self.position['entry_price'],
                'exit_price': actual_exit_price,
                'pnl': net_pnl,
                'gross_pnl': pnl,
                'fees': order.get('fees', 0),
                'slippage_bps': order.get('slippage_bps', 0),
                'holding_time': holding_time,
                'metadata': f"equity={equity:.2f},reason={reason},order_id={order.get('orderId', 'unknown')}"
            }
            
            self.trades.append(trade)
            self._save_trade(trade)
            
            self.logger.info(f"Closed position ({reason}): Net_PnL=${net_pnl:.2f}, "
                           f"Gross_PnL=${pnl:.2f}, Fees=${order.get('fees', 0):.2f}, "
                           f"Slippage={order.get('slippage_bps', 0):.1f}bps, "
                           f"Holding_time={holding_time:.2f}h")
            
            self.position = None
            self.strategy.trailing_stop = None
        else:
            self.execution_metrics['failed_orders'] += 1
            self.logger.error(f"Failed to close position ({reason})")
    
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
                'exit_price', 'pnl', 'gross_pnl', 'fees', 'slippage_bps',
                'holding_time', 'metadata'
            ])
            if not file_exists:
                writer.writeheader()
            writer.writerow(trade)