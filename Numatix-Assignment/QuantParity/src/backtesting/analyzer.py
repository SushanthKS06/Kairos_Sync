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
        """Initialize analyzer with enhanced capabilities."""
        self.logger = create_logger(__name__)
        self.trades_df = None
        self.rolling_metrics = {}
    
    def analyze_trades(self, csv_file: str, backtest_summary: dict = None) -> dict:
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
        
        # Enhanced execution cost analysis
        total_fees = self.trades_df['fees'].sum() if 'fees' in self.trades_df.columns else 0
        avg_slippage_bps = self.trades_df['slippage_bps'].mean() if 'slippage_bps' in self.trades_df.columns else 0
        
        # Net vs Gross PnL analysis
        if 'gross_pnl' in self.trades_df.columns:
            gross_total_pnl = self.trades_df['gross_pnl'].sum()
            execution_cost_impact = (gross_total_pnl - total_pnl) / gross_total_pnl if gross_total_pnl != 0 else 0
        else:
            gross_total_pnl = total_pnl
            execution_cost_impact = 0
        
        # Profit factor (using net PnL)
        winning_trades = self.trades_df[self.trades_df['pnl'] > 0]['pnl'].sum()
        losing_trades = abs(self.trades_df[self.trades_df['pnl'] < 0]['pnl'].sum())
        profit_factor = winning_trades / losing_trades if losing_trades > 0 else float('inf')
        
        # Average win/loss
        avg_win = self.trades_df[self.trades_df['pnl'] > 0]['pnl'].mean() if win_rate > 0 else 0
        avg_loss = self.trades_df[self.trades_df['pnl'] < 0]['pnl'].mean() if win_rate < 1 else 0
        
        # Calculate rolling metrics for visualization hooks
        self._calculate_rolling_metrics(window=10)
        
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
            'expectancy': avg_win * win_rate + avg_loss * (1 - win_rate),
            # Execution cost metrics
            'total_fees': total_fees,
            'avg_slippage_bps': avg_slippage_bps,
            'gross_total_pnl': gross_total_pnl,
            'execution_cost_impact': execution_cost_impact,
            'net_profit_margin': total_pnl / gross_total_pnl if gross_total_pnl != 0 else 0
        }

        if backtest_summary:
            metrics.update({
                'trades_blocked_exposure': backtest_summary.get('trades_blocked_exposure', 0),
                'trades_blocked_regime': backtest_summary.get('trades_blocked_regime', 0),
                'trades_blocked_timefilter': backtest_summary.get('trades_blocked_timefilter', 0),
                'trades_blocked_slippage': backtest_summary.get('trades_blocked_slippage', 0),
                'total_passive_saves': backtest_summary.get('total_passive_saves', 0)
            })

        return metrics
        
    def _calculate_rolling_metrics(self, window: int = 10) -> None:
        """Calculate rolling metrics for visualization hooks."""
        if len(self.trades_df) < window:
            return
        
        # Rolling PnL
        self.rolling_metrics['rolling_pnl'] = self.trades_df['pnl'].rolling(window=window).sum()
        
        # Rolling win rate
        self.rolling_metrics['rolling_win_rate'] = (
            (self.trades_df['pnl'] > 0).rolling(window=window).mean()
        )
        
        # Rolling Sharpe ratio
        rolling_returns = self.trades_df['pnl'] / 10000
        self.rolling_metrics['rolling_sharpe'] = (
            rolling_returns.rolling(window=window).mean() / 
            rolling_returns.rolling(window=window).std() * np.sqrt(252)
        )
        
        # Rolling drawdown
        cumulative_pnl = self.trades_df['pnl'].cumsum()
        rolling_max = cumulative_pnl.rolling(window=window).max()
        self.rolling_metrics['rolling_drawdown'] = (
            (cumulative_pnl - rolling_max) / rolling_max
        )
        
        # Rolling execution costs
        if 'fees' in self.trades_df.columns:
            self.rolling_metrics['rolling_fees'] = (
                self.trades_df['fees'].rolling(window=window).sum()
            )
        
        if 'slippage_bps' in self.trades_df.columns:
            self.rolling_metrics['rolling_avg_slippage'] = (
                self.trades_df['slippage_bps'].rolling(window=window).mean()
            )
    
    def get_rolling_metrics(self) -> dict:
        """Get rolling metrics for visualization."""
        return self.rolling_metrics
    
    def calculate_benchmark_comparison(self, benchmark_returns: pd.Series = None) -> dict:
        """Calculate performance vs benchmark (e.g., buy and hold)."""
        if benchmark_returns is None:
            # Simple buy and hold benchmark simulation
            if len(self.trades_df) == 0:
                return {}
            
            start_date = self.trades_df['timestamp'].min()
            end_date = self.trades_df['timestamp'].max()
            
            # Simulate buy and hold return (placeholder)
            days = (pd.to_datetime(end_date) - pd.to_datetime(start_date)).days
            benchmark_return = 0.1 * (days / 365)  # Assume 10% annual return
        else:
            benchmark_return = benchmark_returns.sum()
        
        strategy_return = self.trades_df['pnl'].sum() / 10000
        
        return {
            'strategy_return': strategy_return,
            'benchmark_return': benchmark_return,
            'excess_return': strategy_return - benchmark_return,
            'information_ratio': (strategy_return - benchmark_return) / 
                               (self.trades_df['pnl'].std() / 10000) if self.trades_df['pnl'].std() > 0 else 0
        }
    
    def get_execution_cost_breakdown(self) -> dict:
        """Get detailed execution cost breakdown."""
        if 'fees' not in self.trades_df.columns:
            return {'error': 'No fee data available'}
        
        total_volume = (self.trades_df['position_size'] * self.trades_df['entry_price']).sum()
        total_fees = self.trades_df['fees'].sum()
        avg_fee_rate = (total_fees / total_volume) * 10000 if total_volume > 0 else 0
        
        cost_breakdown = {
            'total_fees': total_fees,
            'avg_fee_rate_bps': avg_fee_rate,
            'fee_as_pct_of_pnl': abs(total_fees / self.trades_df['pnl'].sum()) if self.trades_df['pnl'].sum() != 0 else 0
        }
        
        if 'slippage_bps' in self.trades_df.columns:
            avg_slippage = self.trades_df['slippage_bps'].mean()
            total_slippage_cost = ((self.trades_df['slippage_bps'] / 10000) * 
                                 self.trades_df['position_size'] * self.trades_df['entry_price']).sum()
            
            cost_breakdown.update({
                'avg_slippage_bps': avg_slippage,
                'total_slippage_cost': total_slippage_cost,
                'slippage_as_pct_of_pnl': abs(total_slippage_cost / self.trades_df['pnl'].sum()) if self.trades_df['pnl'].sum() != 0 else 0
            })
        
        return cost_breakdown
    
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