"""
Comprehensive visualization module for trading performance analysis.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from typing import Optional, List
from ..utils.logger import create_logger

class ChartGenerator:
    """Comprehensive performance visualization suite."""
    
    def __init__(self):
        """Initialize chart generator."""
        self.logger = create_logger(__name__)
        plt.style.use('default')
    
    def plot_equity_curve(self, csv_file: str, show_drawdown: bool = True) -> None:
        """Plot equity curve with optional drawdown overlay."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) == 0:
            self.logger.warning("No trades found for visualization")
            return
        
        # Calculate equity curve
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['equity'] = 10000 + trades_df['cumulative_pnl']
        
        # Calculate drawdown
        trades_df['running_max'] = trades_df['equity'].expanding().max()
        trades_df['drawdown'] = (trades_df['equity'] - trades_df['running_max']) / trades_df['running_max']
        
        if show_drawdown:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), sharex=True)
        else:
            fig, ax1 = plt.subplots(1, 1, figsize=(12, 6))
        
        # Equity curve
        ax1.plot(trades_df['timestamp'], trades_df['equity'], linewidth=2, color='blue')
        ax1.set_title('Equity Curve', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Equity ($)', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.axhline(y=10000, color='red', linestyle='--', alpha=0.5, label='Starting Equity')
        ax1.legend()
        
        # Drawdown
        if show_drawdown:
            ax2.fill_between(trades_df['timestamp'], trades_df['drawdown'], 0, 
                           color='red', alpha=0.3, label='Drawdown')
            ax2.plot(trades_df['timestamp'], trades_df['drawdown'], color='red', linewidth=1)
            ax2.set_title('Drawdown', fontsize=14, fontweight='bold')
            ax2.set_ylabel('Drawdown (%)', fontsize=12)
            ax2.set_xlabel('Date', fontsize=12)
            ax2.grid(True, alpha=0.3)
            ax2.legend()
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Equity curve plotted successfully")
    
    def plot_drawdown_analysis(self, csv_file: str) -> None:
        """Plot detailed drawdown analysis."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) == 0:
            return
        
        # Calculate metrics
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['equity'] = 10000 + trades_df['cumulative_pnl']
        trades_df['running_max'] = trades_df['equity'].expanding().max()
        trades_df['drawdown'] = (trades_df['equity'] - trades_df['running_max']) / trades_df['running_max']
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Drawdown over time
        ax1.fill_between(trades_df['timestamp'], trades_df['drawdown'], 0, 
                        color='red', alpha=0.3)
        ax1.plot(trades_df['timestamp'], trades_df['drawdown'], color='red')
        ax1.set_title('Drawdown Over Time')
        ax1.set_ylabel('Drawdown (%)')
        ax1.grid(True, alpha=0.3)
        
        # Drawdown histogram
        ax2.hist(trades_df['drawdown'], bins=20, alpha=0.7, color='red', edgecolor='black')
        ax2.set_title('Drawdown Distribution')
        ax2.set_xlabel('Drawdown (%)')
        ax2.set_ylabel('Frequency')
        ax2.grid(True, alpha=0.3)
        
        # Underwater curve
        ax3.fill_between(trades_df['timestamp'], trades_df['drawdown'], 0, 
                        color='blue', alpha=0.3)
        ax3.set_title('Underwater Curve')
        ax3.set_ylabel('Drawdown (%)')
        ax3.set_xlabel('Date')
        ax3.grid(True, alpha=0.3)
        
        # Recovery periods
        recovery_periods = self._calculate_recovery_periods(trades_df)
        if recovery_periods:
            ax4.bar(range(len(recovery_periods)), recovery_periods, alpha=0.7, color='green')
            ax4.set_title('Drawdown Recovery Periods')
            ax4.set_xlabel('Drawdown Episode')
            ax4.set_ylabel('Recovery Time (Days)')
            ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Drawdown analysis plotted successfully")
    
    def plot_pnl_scatter(self, csv_file: str) -> None:
        """Plot per-trade PnL scatter plot."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) == 0:
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # PnL scatter over time
        colors = ['green' if pnl > 0 else 'red' for pnl in trades_df['pnl']]
        ax1.scatter(trades_df['timestamp'], trades_df['pnl'], c=colors, alpha=0.6)
        ax1.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        ax1.set_title('Per-Trade PnL Over Time')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('PnL ($)')
        ax1.grid(True, alpha=0.3)
        
        # PnL histogram
        ax2.hist(trades_df['pnl'], bins=20, alpha=0.7, color='blue', edgecolor='black')
        ax2.axvline(x=0, color='red', linestyle='--', alpha=0.7)
        ax2.set_title('PnL Distribution')
        ax2.set_xlabel('PnL ($)')
        ax2.set_ylabel('Frequency')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
        self.logger.info("PnL scatter plot generated successfully")
    
    def plot_rolling_metrics(self, csv_file: str, window: int = 10) -> None:
        """Plot rolling performance metrics."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) < window:
            self.logger.warning(f"Not enough trades for rolling window of {window}")
            return
        
        # Calculate rolling metrics
        trades_df['rolling_pnl'] = trades_df['pnl'].rolling(window=window).sum()
        trades_df['rolling_win_rate'] = (trades_df['pnl'] > 0).rolling(window=window).mean()
        trades_df['rolling_sharpe'] = trades_df['pnl'].rolling(window=window).mean() / trades_df['pnl'].rolling(window=window).std()
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Rolling PnL
        ax1.plot(trades_df['timestamp'], trades_df['rolling_pnl'], linewidth=2, color='blue')
        ax1.axhline(y=0, color='red', linestyle='--', alpha=0.5)
        ax1.set_title(f'Rolling PnL ({window}-trade window)')
        ax1.set_ylabel('PnL ($)')
        ax1.grid(True, alpha=0.3)
        
        # Rolling win rate
        ax2.plot(trades_df['timestamp'], trades_df['rolling_win_rate'], linewidth=2, color='green')
        ax2.axhline(y=0.5, color='red', linestyle='--', alpha=0.5)
        ax2.set_title(f'Rolling Win Rate ({window}-trade window)')
        ax2.set_ylabel('Win Rate')
        ax2.grid(True, alpha=0.3)
        
        # Rolling Sharpe ratio
        ax3.plot(trades_df['timestamp'], trades_df['rolling_sharpe'], linewidth=2, color='purple')
        ax3.axhline(y=0, color='red', linestyle='--', alpha=0.5)
        ax3.set_title(f'Rolling Sharpe Ratio ({window}-trade window)')
        ax3.set_ylabel('Sharpe Ratio')
        ax3.set_xlabel('Date')
        ax3.grid(True, alpha=0.3)
        
        # Trade frequency
        trades_df['trade_count'] = range(1, len(trades_df) + 1)
        ax4.plot(trades_df['timestamp'], trades_df['trade_count'], linewidth=2, color='orange')
        ax4.set_title('Cumulative Trade Count')
        ax4.set_ylabel('Number of Trades')
        ax4.set_xlabel('Date')
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Rolling metrics plotted successfully")
    
    def plot_multi_symbol_comparison(self, results: dict) -> None:
        """Plot multi-symbol comparison results."""
        if not results or 'results' not in results:
            self.logger.error("No multi-symbol results to plot")
            return
        
        symbol_data = results['results']
        valid_symbols = {k: v for k, v in symbol_data.items() if 'error' not in v}
        
        if not valid_symbols:
            self.logger.error("No valid symbol results to plot")
            return
        
        symbols = list(valid_symbols.keys())
        returns = [v['total_return'] for v in valid_symbols.values()]
        trades = [v['trades'] for v in valid_symbols.values()]
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # Returns comparison
        bars1 = ax1.bar(symbols, returns, alpha=0.7, color=['green' if r > 0 else 'red' for r in returns])
        ax1.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        ax1.set_title('Total Returns by Symbol')
        ax1.set_ylabel('Total Return (%)')
        ax1.set_xlabel('Symbol')
        ax1.grid(True, alpha=0.3)
        
        # Add value labels on bars
        for bar, return_val in zip(bars1, returns):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{return_val:.2%}', ha='center', va='bottom' if height > 0 else 'top')
        
        # Trade count comparison
        bars2 = ax2.bar(symbols, trades, alpha=0.7, color='blue')
        ax2.set_title('Number of Trades by Symbol')
        ax2.set_ylabel('Number of Trades')
        ax2.set_xlabel('Symbol')
        ax2.grid(True, alpha=0.3)
        
        # Add value labels on bars
        for bar, trade_count in zip(bars2, trades):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{trade_count}', ha='center', va='bottom')
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Multi-symbol comparison plotted successfully")
    
    def _calculate_recovery_periods(self, trades_df: pd.DataFrame) -> List[int]:
        """Calculate recovery periods for drawdown episodes."""
        recovery_periods = []
        in_drawdown = False
        drawdown_start = None
        
        for i, row in trades_df.iterrows():
            if row['drawdown'] < 0 and not in_drawdown:
                # Start of drawdown
                in_drawdown = True
                drawdown_start = row['timestamp']
            elif row['drawdown'] >= 0 and in_drawdown:
                # End of drawdown
                in_drawdown = False
                if drawdown_start:
                    recovery_days = (row['timestamp'] - drawdown_start).days
                    recovery_periods.append(recovery_days)
        
        return recovery_periods