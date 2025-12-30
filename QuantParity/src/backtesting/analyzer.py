"""
Backtest results analyzer for performance metrics and visualizations.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from ..utils.logger import create_logger

class Analyzer:
    """Analyzer for backtest performance metrics and visualizations."""
    
    def __init__(self):
        """Initialize analyzer."""
        self.logger = create_logger(__name__)
        self.trades_df = None
    
    def analyze_trades(self, csv_file: str) -> dict:
        """Analyze trades with enhanced metrics and visualization hooks."""
        self.trades_df = pd.read_csv(csv_file)
        self.trades_df['timestamp'] = pd.to_datetime(self.trades_df['timestamp'])
        
        if len(self.trades_df) == 0:
            return {'error': 'No trades found'}
        
        # Calculate enhanced metrics
        total_pnl = self.trades_df['pnl'].sum()
        win_rate = (self.trades_df['pnl'] > 0).mean()
        avg_holding_time = self.trades_df['holding_time'].mean()
        
        # Calculate returns for risk metrics
        returns = self.trades_df['pnl'] / 10000
        sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
        
        # Sortino ratio (downside deviation)
        negative_returns = returns[returns < 0]
        downside_std = negative_returns.std() if len(negative_returns) > 0 else 0
        sortino_ratio = returns.mean() / downside_std * np.sqrt(252) if downside_std > 0 else 0
        
        # Calculate max drawdown
        cumulative_pnl = self.trades_df['pnl'].cumsum()
        running_max = cumulative_pnl.expanding().max()
        drawdown = (cumulative_pnl - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # Calmar ratio
        compound_return = (1 + total_pnl / 10000) - 1
        calmar_ratio = compound_return / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # Calculate exposure
        total_time = (self.trades_df['timestamp'].max() - self.trades_df['timestamp'].min()).total_seconds() / 3600
        exposure = self.trades_df['holding_time'].sum() / total_time if total_time > 0 else 0
        
        # Profit factor
        winning_trades = self.trades_df[self.trades_df['pnl'] > 0]['pnl'].sum()
        losing_trades = abs(self.trades_df[self.trades_df['pnl'] < 0]['pnl'].sum())
        profit_factor = winning_trades / losing_trades if losing_trades > 0 else float('inf')
        
        # Average win/loss
        avg_win = self.trades_df[self.trades_df['pnl'] > 0]['pnl'].mean() if win_rate > 0 else 0
        avg_loss = self.trades_df[self.trades_df['pnl'] < 0]['pnl'].mean() if win_rate < 1 else 0
        
        metrics = {
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'calmar_ratio': calmar_ratio,
            'max_drawdown': max_drawdown,
            'compound_return': compound_return,
            'win_rate': win_rate,
            'exposure': exposure,
            'avg_holding_time': avg_holding_time,
            'total_trades': len(self.trades_df),
            'total_pnl': total_pnl,
            'profit_factor': profit_factor,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'expectancy': avg_win * win_rate + avg_loss * (1 - win_rate)
        }
        
        self.logger.info(f"Enhanced analysis complete: {metrics}")
        return metrics
    
    def plot_equity_curve(self) -> None:
        """Plot equity curve from trades."""
        if self.trades_df is None:
            self.logger.error("No trades data loaded")
            return
        
        cumulative_pnl = self.trades_df['pnl'].cumsum()
        equity_curve = 10000 + cumulative_pnl
        
        plt.figure(figsize=(12, 6))
        plt.plot(self.trades_df['timestamp'], equity_curve)
        plt.title('Equity Curve')
        plt.xlabel('Date')
        plt.ylabel('Equity')
        plt.grid(True)
        plt.show()