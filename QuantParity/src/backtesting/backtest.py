"""
Backtesting engine for strategy evaluation.
"""

import pandas as pd
from datetime import datetime, timedelta
import csv
from ..utils.data import fetch_historical
from ..utils.logger import create_logger

class BacktestEngine:
    """Backtesting engine that executes strategy on historical data."""
    
    def __init__(self, strategy, config):
        """Initialize backtest engine."""
        self.strategy = strategy
        self.config = config
        self.logger = create_logger(__name__)
        self.trades = []
    
    def run_backtest(self, start_date: str, end_date: str) -> dict:
        """Run backtest with enhanced risk management."""
        self.logger.info(f"Starting backtest from {start_date} to {end_date}")
        
        # Fetch data
        df_15m = fetch_historical(self.config.symbol, '15m', start_date, end_date)
        df_1h = fetch_historical(self.config.symbol, '1h', start_date, end_date)
        
        # Prepare data
        data = self.strategy.prepare_data(df_15m, df_1h)
        
        equity = 10000  # Starting equity
        position = None
        daily_start_equity = equity
        
        for i in range(len(data)):
            current_data = data.iloc[:i+1]
            self.strategy.current_data = current_data
            
            signal = self.strategy.generate_signal()
            current_price = current_data.iloc[-1]['close']
            timestamp = current_data.index[-1]
            
            # Reset daily equity tracking at start of new day
            if i == 0 or timestamp.date() != data.index[i-1].date():
                self.strategy.daily_start_equity = equity
            
            # Update trailing stop if in position
            if position:
                self.strategy.trailing_stop = self.strategy.update_trailing_stop(
                    current_price, position['direction']
                )
                
                # Check trailing stop
                if self._check_trailing_stop_backtest(current_price, position):
                    exit_price = current_price
                    pnl = self._calculate_pnl(position, exit_price)
                    equity += pnl
                    
                    # Update strategy with trade result
                    self.strategy.update_trade_result(pnl)
                    
                    holding_time = (timestamp - position['entry_time']).total_seconds() / 3600
                    
                    trade = {
                        'timestamp': timestamp,
                        'direction': position['direction'],
                        'position_size': position['size'],
                        'entry_price': position['entry_price'],
                        'exit_price': exit_price,
                        'pnl': pnl,
                        'holding_time': holding_time,
                        'metadata': f"equity={equity:.2f},reason=trailing_stop"
                    }
                    self.trades.append(trade)
                    position = None
                    self.strategy.trailing_stop = None
            
            # Close existing position
            if position and (signal != position['direction'] or signal == 'HOLD'):
                exit_price = current_price
                pnl = self._calculate_pnl(position, exit_price)
                equity += pnl
                
                # Update strategy with trade result
                self.strategy.update_trade_result(pnl)
                
                holding_time = (timestamp - position['entry_time']).total_seconds() / 3600
                
                trade = {
                    'timestamp': timestamp,
                    'direction': position['direction'],
                    'position_size': position['size'],
                    'entry_price': position['entry_price'],
                    'exit_price': exit_price,
                    'pnl': pnl,
                    'holding_time': holding_time,
                    'metadata': f"equity={equity:.2f},reason=signal_change"
                }
                self.trades.append(trade)
                position = None
                self.strategy.trailing_stop = None
            
            # Open new position
            if signal in ['LONG', 'SHORT'] and position is None:
                size = self.strategy.compute_position_size(equity)
                if size > 0:  # Only open if size is valid
                    stop_loss, take_profit = self.strategy.compute_stop_loss_tp(current_price, signal)
                    
                    # Initialize trailing stop
                    self.strategy.trailing_stop = self.strategy.update_trailing_stop(current_price, signal)
                    
                    position = {
                        'direction': signal,
                        'entry_price': current_price,
                        'entry_time': timestamp,
                        'size': size,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit
                    }
        
        # Save trades
        self._save_trades('data/backtest_trades.csv')
        
        self.logger.info(f"Backtest completed. {len(self.trades)} trades executed.")
        return {'trades': len(self.trades), 'final_equity': equity}
    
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
        """Save trades to CSV file."""
        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp', 'direction', 'position_size', 'entry_price',
                'exit_price', 'pnl', 'holding_time', 'metadata'
            ])
            writer.writeheader()
            writer.writerows(self.trades)