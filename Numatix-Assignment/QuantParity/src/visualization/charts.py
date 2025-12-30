"""
Comprehensive visualization module for trading performance analysis.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
from typing import Optional, List, Dict, Any
from ..utils.logger import create_logger

class ChartGenerator:
    """Comprehensive performance visualization suite."""
    
    def __init__(self):
        """Initialize chart generator with enhanced styling."""
        self.logger = create_logger(__name__)
        plt.style.use('default')
        # Set color palette for consistency
        self.colors = {
            'equity': '#2E86AB',
            'drawdown': '#A23B72',
            'profit': '#F18F01',
            'loss': '#C73E1D',
            'benchmark': '#7209B7',
            'volatility': '#90A959'
        }
    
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
        
    def plot_equity_curve_with_volatility_overlay(self, csv_file: str, show_drawdown: bool = True) -> None:
        """Plot equity curve with rolling volatility overlay."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) == 0:
            self.logger.warning("No trades found for visualization")
            return
        
        # Calculate equity curve and volatility
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['equity'] = 10000 + trades_df['cumulative_pnl']
        trades_df['running_max'] = trades_df['equity'].expanding().max()
        trades_df['drawdown'] = (trades_df['equity'] - trades_df['running_max']) / trades_df['running_max']
        
        # Calculate rolling volatility (20-trade window)
        window = min(20, len(trades_df) // 2)
        trades_df['rolling_vol'] = trades_df['pnl'].rolling(window=window).std()
        
        if show_drawdown:
            fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(15, 12), sharex=True)
        else:
            fig, (ax1, ax3) = plt.subplots(2, 1, figsize=(15, 10), sharex=True)
        
        # Equity curve
        ax1.plot(trades_df['timestamp'], trades_df['equity'], 
                linewidth=2, color=self.colors['equity'], label='Equity')
        ax1.axhline(y=10000, color=self.colors['loss'], linestyle='--', alpha=0.5, label='Starting Equity')
        ax1.set_title('Equity Curve with Volatility Overlay', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Equity ($)', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # Drawdown
        if show_drawdown:
            ax2.fill_between(trades_df['timestamp'], trades_df['drawdown'], 0, 
                           color=self.colors['drawdown'], alpha=0.3, label='Drawdown')
            ax2.plot(trades_df['timestamp'], trades_df['drawdown'], 
                    color=self.colors['drawdown'], linewidth=1)
            ax2.set_title('Drawdown', fontsize=14, fontweight='bold')
            ax2.set_ylabel('Drawdown (%)', fontsize=12)
            ax2.grid(True, alpha=0.3)
            ax2.legend()
        
        # Rolling volatility overlay
        ax3.plot(trades_df['timestamp'], trades_df['rolling_vol'], 
                color=self.colors['volatility'], linewidth=2, label=f'Rolling Volatility ({window}-trade)')
        ax3.set_title('Rolling PnL Volatility', fontsize=14, fontweight='bold')
        ax3.set_ylabel('Volatility ($)', fontsize=12)
        ax3.set_xlabel('Date', fontsize=12)
        ax3.grid(True, alpha=0.3)
        ax3.legend()
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Equity curve with volatility overlay plotted successfully")
    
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
    
    def plot_equity_vs_benchmark(self, csv_file: str, benchmark_return: float = 0.1) -> None:
        """Plot equity curve vs benchmark (e.g., BTC buy and hold)."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) == 0:
            return
        
        # Calculate strategy equity
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['equity'] = 10000 + trades_df['cumulative_pnl']
        
        # Calculate benchmark (simple linear growth)
        start_date = trades_df['timestamp'].min()
        end_date = trades_df['timestamp'].max()
        
        trades_df['days_elapsed'] = (trades_df['timestamp'] - start_date).dt.days
        trades_df['benchmark_equity'] = 10000 * (1 + benchmark_return * trades_df['days_elapsed'] / 365)
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 10), sharex=True)
        
        # Equity comparison
        ax1.plot(trades_df['timestamp'], trades_df['equity'], 
                linewidth=2, color=self.colors['equity'], label='Strategy')
        ax1.plot(trades_df['timestamp'], trades_df['benchmark_equity'], 
                linewidth=2, color=self.colors['benchmark'], label=f'Benchmark ({benchmark_return:.1%} annual)')
        ax1.set_title('Strategy vs Benchmark Performance', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Equity ($)', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # Excess return
        trades_df['excess_return'] = (trades_df['equity'] - trades_df['benchmark_equity']) / trades_df['benchmark_equity']
        ax2.plot(trades_df['timestamp'], trades_df['excess_return'], 
                linewidth=2, color=self.colors['profit'], label='Excess Return')
        ax2.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        ax2.fill_between(trades_df['timestamp'], trades_df['excess_return'], 0, 
                        where=(trades_df['excess_return'] >= 0), 
                        color=self.colors['profit'], alpha=0.3, label='Outperformance')
        ax2.fill_between(trades_df['timestamp'], trades_df['excess_return'], 0, 
                        where=(trades_df['excess_return'] < 0), 
                        color=self.colors['loss'], alpha=0.3, label='Underperformance')
        ax2.set_title('Excess Return vs Benchmark', fontsize=14, fontweight='bold')
        ax2.set_ylabel('Excess Return (%)', fontsize=12)
        ax2.set_xlabel('Date', fontsize=12)
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Equity vs benchmark comparison plotted successfully")
        """Plot drawdown heatmap per time window."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) == 0:
            return
        
        # Calculate equity and drawdown
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['equity'] = 10000 + trades_df['cumulative_pnl']
        trades_df['running_max'] = trades_df['equity'].expanding().max()
        trades_df['drawdown'] = (trades_df['equity'] - trades_df['running_max']) / trades_df['running_max']
        
        # Create time windows
        trades_df['date'] = trades_df['timestamp'].dt.date
        trades_df['week'] = trades_df['timestamp'].dt.isocalendar().week
        trades_df['month'] = trades_df['timestamp'].dt.month
        
        # Group by time windows and calculate max drawdown per window
        weekly_dd = trades_df.groupby(['timestamp.dt.year', 'week'])['drawdown'].min().reset_index()
        monthly_dd = trades_df.groupby(['timestamp.dt.year', 'month'])['drawdown'].min().reset_index()
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 10))
        
        # Weekly drawdown heatmap
        if len(weekly_dd) > 1:
            weekly_pivot = weekly_dd.pivot(index='timestamp.dt.year', columns='week', values='drawdown')
            sns.heatmap(weekly_pivot, annot=True, fmt='.2%', cmap='Reds', 
                       ax=ax1, cbar_kws={'label': 'Max Drawdown'})
            ax1.set_title('Weekly Maximum Drawdown Heatmap', fontsize=14, fontweight='bold')
            ax1.set_xlabel('Week of Year')
            ax1.set_ylabel('Year')
        
        # Monthly drawdown heatmap
        if len(monthly_dd) > 1:
            monthly_pivot = monthly_dd.pivot(index='timestamp.dt.year', columns='month', values='drawdown')
            sns.heatmap(monthly_pivot, annot=True, fmt='.2%', cmap='Reds', 
                       ax=ax2, cbar_kws={'label': 'Max Drawdown'})
            ax2.set_title('Monthly Maximum Drawdown Heatmap', fontsize=14, fontweight='bold')
            ax2.set_xlabel('Month')
            ax2.set_ylabel('Year')
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Drawdown heatmap plotted successfully")
    
    def plot_multi_symbol_violin_comparison(self, results: dict) -> None:
        """Plot multi-symbol return comparative violin plot."""
        if not results or 'results' not in results:
            self.logger.error("No multi-symbol results to plot")
            return
        
        symbol_data = results['results']
        valid_symbols = {k: v for k, v in symbol_data.items() if 'error' not in v}
        
        if not valid_symbols:
            self.logger.error("No valid symbol results to plot")
            return
        
        # Prepare data for violin plot (simulate return distributions)
        plot_data = []
        for symbol, data in valid_symbols.items():
            # Simulate return distribution around the actual return
            actual_return = data['total_return']
            # Create synthetic distribution for visualization
            synthetic_returns = np.random.normal(actual_return, abs(actual_return) * 0.2, 100)
            for ret in synthetic_returns:
                plot_data.append({'Symbol': symbol, 'Return': ret})
        
        plot_df = pd.DataFrame(plot_data)
        
        fig, ax = plt.subplots(1, 1, figsize=(12, 8))
        
        # Create violin plot
        sns.violinplot(data=plot_df, x='Symbol', y='Return', ax=ax, palette='Set2')
        ax.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax.set_title('Multi-Symbol Return Distribution Comparison', fontsize=14, fontweight='bold')
        ax.set_ylabel('Return (%)', fontsize=12)
        ax.set_xlabel('Symbol', fontsize=12)
        ax.grid(True, alpha=0.3)
        
        # Add actual return points
        for i, (symbol, data) in enumerate(valid_symbols.items()):
            ax.scatter(i, data['total_return'], color='red', s=100, zorder=5, label='Actual Return' if i == 0 else '')
        
        if len(valid_symbols) > 0:
            ax.legend()
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Multi-symbol violin comparison plotted successfully")
    
    def plot_parameter_heatmap(self, parameter_results: dict) -> None:
        """Plot parameter sensitivity heatmap."""
        if not parameter_results or 'all_results' not in parameter_results:
            self.logger.error("No parameter results to plot")
            return
        
        results = parameter_results['all_results']
        if not results:
            return
        
        # Convert results to DataFrame
        df = pd.DataFrame(results)
        
        # Create pivot table for heatmap
        if 'atr_sl_mult' in df.columns and 'atr_tp_mult' in df.columns:
            pivot_table = df.pivot_table(
                values='total_return', 
                index='atr_sl_mult', 
                columns='atr_tp_mult', 
                aggfunc='mean'
            )
            
            fig, ax = plt.subplots(1, 1, figsize=(10, 8))
            
            sns.heatmap(pivot_table, annot=True, fmt='.2%', cmap='RdYlGn', 
                       ax=ax, cbar_kws={'label': 'Total Return'})
            ax.set_title('Parameter Sensitivity Heatmap\n(ATR Stop Loss vs Take Profit Multipliers)', 
                        fontsize=14, fontweight='bold')
            ax.set_xlabel('ATR Take Profit Multiplier', fontsize=12)
            ax.set_ylabel('ATR Stop Loss Multiplier', fontsize=12)
            
            plt.tight_layout()
            plt.show()
            self.logger.info("Parameter heatmap plotted successfully")
    
    def plot_stress_test_overlay(self, stress_results: dict, csv_file: str) -> None:
        """Plot stress test results as overlay on equity curve."""
        try:
            trades_df = pd.read_csv(csv_file)
            trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        except FileNotFoundError:
            self.logger.error(f"File {csv_file} not found")
            return
        
        if len(trades_df) == 0 or not stress_results:
            return
        
        # Calculate base equity curve
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['equity'] = 10000 + trades_df['cumulative_pnl']
        
        fig, ax = plt.subplots(1, 1, figsize=(15, 8))
        
        # Plot base equity curve
        ax.plot(trades_df['timestamp'], trades_df['equity'], 
               linewidth=3, color=self.colors['equity'], label='Normal Conditions', alpha=0.8)
        
        # Plot stress test scenarios
        colors = ['red', 'orange', 'purple']
        scenarios = ['macro_regime', 'volume_shock', 'price_gaps']
        
        for i, scenario in enumerate(scenarios):
            if scenario in stress_results and 'results' in stress_results[scenario]:
                scenario_results = stress_results[scenario]['results']
                
                # Find worst case scenario
                worst_case = None
                worst_return = float('inf')
                
                for case_name, case_data in scenario_results.items():
                    if 'error' not in case_data and 'total_return' in case_data:
                        if case_data['total_return'] < worst_return:
                            worst_return = case_data['total_return']
                            worst_case = case_name
                
                if worst_case:
                    # Simulate stressed equity curve (simplified)
                    stress_multiplier = 1 + worst_return
                    stressed_equity = 10000 + (trades_df['cumulative_pnl'] * stress_multiplier)
                    
                    ax.plot(trades_df['timestamp'], stressed_equity, 
                           linewidth=2, color=colors[i], alpha=0.7, linestyle='--',
                           label=f'{scenario.replace("_", " ").title()} (Worst Case)')
        
        ax.set_title('Equity Curve with Stress Test Overlays', fontsize=14, fontweight='bold')
        ax.set_ylabel('Equity ($)', fontsize=12)
        ax.set_xlabel('Date', fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        plt.tight_layout()
        plt.show()
        self.logger.info("Stress test overlay plotted successfully")

    def plot_filter_impact(self, metrics: dict) -> None:
        """Plot the impact of trade filters."""
        filter_metrics = {
            'Exposure': metrics.get('trades_blocked_exposure', 0),
            'Regime': metrics.get('trades_blocked_regime', 0),
            'Time': metrics.get('trades_blocked_timefilter', 0),
            'Slippage': metrics.get('trades_blocked_slippage', 0)
        }
        
        names = list(filter_metrics.keys())
        values = list(filter_metrics.values())
        
        if sum(values) == 0:
            self.logger.info("No trades blocked by filters. Skipping impact plot.")
            return

        fig, ax = plt.subplots(figsize=(10, 6))
        bars = ax.bar(names, values, color=self.colors['loss'], alpha=0.7)
        ax.set_title('Trade Filter Impact Analysis', fontsize=14, fontweight='bold')
        ax.set_ylabel('Number of Blocked Trades', fontsize=12)
        ax.grid(True, axis='y', alpha=0.3)

        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2.0, height, f'{height}', ha='center', va='bottom')

        passive_saves = metrics.get('total_passive_saves', 0)
        ax.text(0.95, 0.95, f'Passive Savings: ${passive_saves:.2f}',
                transform=ax.transAxes, ha='right', va='top',
                bbox=dict(boxstyle='round,pad=0.5', fc=self.colors['profit'], alpha=0.2))

        plt.tight_layout()
        plt.show()
        self.logger.info("Filter impact analysis plotted successfully.")