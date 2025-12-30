"""
Backtesting engine for strategy evaluation.
"""

import pandas as pd
from datetime import datetime, timedelta
import csv
import random
from ..utils.data import fetch_historical
from ..utils.logger import create_logger

class BacktestExecutionSimulator:
    """Simulates realistic execution conditions in backtesting."""
    
    def __init__(self, config):
        self.config = config
        self.logger = create_logger(__name__)
    
    def apply_slippage(self, price: float, side: str, atr: float = None) -> float:
        """Apply slippage simulation identical to live trading."""
        base_slippage_pct = self.config.slippage_bps / 10000
        
        if atr and atr > 0:
            volatility_factor = min(self.config.volatility_slippage_multiplier, atr / price * 100)
            base_slippage_pct *= (1 + volatility_factor)
        
        random_factor = random.uniform(0.5, 1.5)
        final_slippage_pct = base_slippage_pct * random_factor
        
        if side.upper() == 'BUY':
            return price * (1 + final_slippage_pct)
        else:
            return price * (1 - final_slippage_pct)
    
    def calculate_fees(self, quantity: float, price: float, is_maker: bool = False) -> float:
        """Calculate trading fees."""
        fee_rate_bps = self.config.maker_fee_bps if is_maker else self.config.taker_fee_bps
        fee_rate = fee_rate_bps / 10000
        return quantity * price * fee_rate

class BacktestEngine:
    """Enhanced backtesting engine with execution realism."""
    
    def __init__(self, strategy, config):
        """Initialize backtest engine with execution simulator."""
        self.strategy = strategy
        self.config = config
        self.logger = create_logger(__name__)
        self.trades = []
        self.execution_sim = BacktestExecutionSimulator(config)
        self.total_fees_paid = 0
        self.total_slippage_cost = 0
        self.trades_blocked_slippage = 0
        self.total_passive_saves = 0

    def run_backtest(self, start_date: str, end_date: str) -> dict:
        """Run backtest with enhanced risk management."""
        self.logger.info(f"Starting backtest from {start_date} to {end_date}")
        
        df_15m = fetch_historical(self.config.symbol, '15m', start_date, end_date)
        df_1h = fetch_historical(self.config.symbol, '1h', start_date, end_date)
        data = self.strategy.prepare_data(df_15m, df_1h)
        
        equity = 10000
        position = None
        last_timestamp = None
        
        for i in range(len(data)):
            if i + 1 >= len(data): continue

            current_data = data.iloc[:i+1]
            self.strategy.current_data = current_data
            
            signal = self.strategy.generate_signal()
            current_price = current_data.iloc[-1]['close']
            current_atr = current_data.iloc[-1]['atr']
            timestamp = current_data.index[-1]
            
            if last_timestamp:
                elapsed_hours = (timestamp - last_timestamp).total_seconds() / 3600
                self.strategy.update_time_tracking(elapsed_hours)
            last_timestamp = timestamp
            
            if i == 0 or timestamp.date() != data.index[i-1].date():
                self.strategy.daily_start_equity = equity
            
            if position:
                self.strategy.trailing_stop = self.strategy.update_trailing_stop(current_price, position['direction'])
                if self._check_trailing_stop_backtest(current_price, position):
                    exit_price, fees, slippage_cost = self._execute_exit_order(current_price, position, current_atr)
                    pnl = self._calculate_pnl(position, exit_price)
                    net_pnl = pnl - fees
                    equity += net_pnl
                    
                    self.total_fees_paid += fees
                    self.total_slippage_cost += slippage_cost
                    
                    holding_time = (timestamp - position['entry_time']).total_seconds() / 3600
                    self.strategy.update_trade_result(net_pnl, holding_time, timestamp)
                    
                    trade = self._create_trade_record(timestamp, position, exit_price, net_pnl, pnl, fees, slippage_cost, holding_time, equity, "trailing_stop")
                    self.trades.append(trade)
                    position = None
                    self.strategy.trailing_stop = None
            
            if position and (signal != position['direction'] or signal == 'HOLD'):
                exit_price, fees, slippage_cost = self._execute_exit_order(current_price, position, current_atr)
                pnl = self._calculate_pnl(position, exit_price)
                net_pnl = pnl - fees
                equity += net_pnl

                self.total_fees_paid += fees
                self.total_slippage_cost += slippage_cost

                holding_time = (timestamp - position['entry_time']).total_seconds() / 3600
                self.strategy.update_trade_result(net_pnl, holding_time, timestamp)
                
                trade = self._create_trade_record(timestamp, position, exit_price, net_pnl, pnl, fees, slippage_cost, holding_time, equity, "signal_change")
                self.trades.append(trade)
                position = None
                self.strategy.trailing_stop = None
            
            if signal in ['LONG', 'SHORT'] and position is None:
                size = self.strategy.compute_position_size(equity, timestamp)
                if size > 0:
                    if current_atr and current_price > 0:
                        expected_slippage_bps = self.config.slippage_bps + (current_atr / current_price * 10000 * self.config.volatility_slippage_multiplier)
                        if expected_slippage_bps > self.config.slippage_cut_threshold_bps:
                            self.trades_blocked_slippage += 1
                            continue

                    if self.config.maker_only_mode:
                        # Simulate passive order fill
                        limit_price = current_price
                        next_candle = data.iloc[i+1]
                        
                        filled = False
                        if signal == 'LONG' and next_candle['low'] <= limit_price:
                            filled = True
                        elif signal == 'SHORT' and next_candle['high'] >= limit_price:
                            filled = True
                        
                        if filled:
                            entry_price = limit_price
                            fees = self.execution_sim.calculate_fees(size, entry_price, is_maker=True)
                            
                            market_price_sim = self.execution_sim.apply_slippage(current_price, signal, current_atr)
                            taker_fees = self.execution_sim.calculate_fees(size, market_price_sim, is_maker=False)
                            self.total_passive_saves += abs(market_price_sim - entry_price) * size + (taker_fees - fees)

                            self.total_fees_paid += fees
                            position = self._create_position(signal, entry_price, timestamp, size)
                    else:
                        # Simulate market order
                        entry_price, fees, slippage_cost = self._execute_entry_order(current_price, signal, size, current_atr)
                        self.total_fees_paid += fees
                        self.total_slippage_cost += slippage_cost
                        position = self._create_position(signal, entry_price, timestamp, size)

        self._save_trades('data/backtest_trades.csv')
        
        total_return = (equity - 10000) / 10000
        self.logger.info(f"Backtest completed. {len(self.trades)} trades executed.")
        return {
            'trades': len(self.trades), 
            'final_equity': equity, 
            'total_return': total_return, 
            'total_fees': self.total_fees_paid, 
            'total_slippage_cost': self.total_slippage_cost, 
            'net_return': total_return,
            'trades_blocked_slippage': self.trades_blocked_slippage,
            'total_passive_saves': self.total_passive_saves,
            'trades_blocked_exposure': self.strategy.trades_blocked_exposure,
            'trades_blocked_regime': self.strategy.trades_blocked_regime,
            'trades_blocked_timefilter': self.strategy.trades_blocked_timefilter
        }

    def _create_position(self, signal, entry_price, timestamp, size):
        self.strategy.trailing_stop = self.strategy.update_trailing_stop(entry_price, signal)
        return {
            'direction': signal, 'entry_price': entry_price, 'entry_time': timestamp, 'size': size
        }

    def _execute_entry_order(self, price: float, side: str, size: float, atr: float = None) -> tuple:
        """Execute entry order with slippage and fees."""
        execution_price = self.execution_sim.apply_slippage(price, side, atr)
        fees = self.execution_sim.calculate_fees(size, execution_price, is_maker=False)
        slippage_cost = abs(execution_price - price) * size
        return execution_price, fees, slippage_cost
    
    def _execute_exit_order(self, price: float, position: dict, atr: float = None) -> tuple:
        """Execute exit order with slippage and fees."""
        side = 'SELL' if position['direction'] == 'LONG' else 'BUY'
        execution_price = self.execution_sim.apply_slippage(price, side, atr)
        fees = self.execution_sim.calculate_fees(position['size'], execution_price, is_maker=position.get('is_maker', False))
        slippage_cost = abs(execution_price - price) * position['size']
        return execution_price, fees, slippage_cost
    
    def _create_trade_record(self, timestamp, position, exit_price, net_pnl, gross_pnl, 
                           fees, slippage_cost, holding_time, equity, reason) -> dict:
        """Create comprehensive trade record."""
        slippage_bps = (slippage_cost / (position['size'] * position['entry_price'])) * 10000 if position['size'] > 0 and position['entry_price'] > 0 else 0
        
        return {
            'timestamp': timestamp, 'direction': position['direction'], 'position_size': position['size'],
            'entry_price': position['entry_price'], 'exit_price': exit_price, 'pnl': net_pnl,
            'gross_pnl': gross_pnl, 'fees': fees, 'slippage_bps': slippage_bps,
            'holding_time': holding_time, 'metadata': f"equity={equity:.2f},reason={reason}"
        }

    def _check_trailing_stop_backtest(self, current_price: float, position: dict) -> bool:
        """Check trailing stop for backtest."""
        if self.strategy.trailing_stop is None:
            return False
        
        if position['direction'] == 'LONG':
            return current_price <= self.strategy.trailing_stop
        else:  # SHORT
            return current_price >= self.strategy.trailing_stop
    
    def _calculate_pnl(self, position: dict, exit_price: float) -> float:
        """Calculate PnL for a position."""
        if position['direction'] == 'LONG':
            return position['size'] * (exit_price - position['entry_price'])
        else:
            return position['size'] * (position['entry_price'] - exit_price)
    
    def _save_trades(self, filename: str) -> None:
        """Save trades to CSV file with enhanced fields."""
        if not self.trades:
            return
        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=self.trades[0].keys())
            writer.writeheader()
            writer.writerows(self.trades)