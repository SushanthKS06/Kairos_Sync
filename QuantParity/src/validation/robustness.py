"""
Robustness validation module for strategy testing.
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any
from ..backtesting.backtest import BacktestEngine
from ..utils.logger import create_logger

class RobustnessValidator:
    """Robustness testing tools for strategy validation."""
    
    def __init__(self, strategy, config):
        """Initialize robustness validator."""
        self.strategy = strategy
        self.config = config
        self.logger = create_logger(__name__)
    
    def walk_forward_validation(self, start_date: str, end_date: str, window_months: int = 3) -> Dict[str, Any]:
        """Perform walk-forward validation over rolling windows."""
        self.logger.info(f"Starting walk-forward validation from {start_date} to {end_date}")
        
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        results = []
        current_start = start
        
        while current_start < end:
            current_end = current_start + timedelta(days=window_months * 30)
            if current_end > end:
                current_end = end
            
            # Run backtest for this window
            engine = BacktestEngine(self.strategy, self.config)
            result = engine.run_backtest(
                current_start.strftime('%Y-%m-%d'),
                current_end.strftime('%Y-%m-%d')
            )
            
            results.append({
                'start': current_start.strftime('%Y-%m-%d'),
                'end': current_end.strftime('%Y-%m-%d'),
                'trades': result['trades'],
                'final_equity': result['final_equity']
            })
            
            current_start = current_end
        
        # Calculate aggregate metrics
        total_trades = sum(r['trades'] for r in results)
        avg_equity = np.mean([r['final_equity'] for r in results])
        equity_std = np.std([r['final_equity'] for r in results])
        
        summary = {
            'total_windows': len(results),
            'total_trades': total_trades,
            'avg_final_equity': avg_equity,
            'equity_std': equity_std,
            'consistency_score': avg_equity / equity_std if equity_std > 0 else 0,
            'results': results
        }
        
        self.logger.info(f"Walk-forward validation completed: {summary}")
        return summary
    
    def monte_carlo_simulation(self, num_simulations: int = 1000) -> Dict[str, Any]:
        """Run Monte Carlo simulation on trade sequences."""
        self.logger.info(f"Starting Monte Carlo simulation with {num_simulations} runs")
        
        # Load existing trades
        try:
            trades_df = pd.read_csv('data/backtest_trades.csv')
        except FileNotFoundError:
            self.logger.error("No backtest trades found. Run backtest first.")
            return {}
        
        if len(trades_df) == 0:
            return {'error': 'No trades available for simulation'}
        
        trade_returns = trades_df['pnl'].values
        simulation_results = []
        
        for _ in range(num_simulations):
            # Randomly shuffle trade sequence
            shuffled_returns = np.random.choice(trade_returns, size=len(trade_returns), replace=True)
            cumulative_pnl = np.cumsum(shuffled_returns)
            final_equity = 10000 + cumulative_pnl[-1]
            max_dd = np.min(cumulative_pnl) / 10000
            
            simulation_results.append({
                'final_equity': final_equity,
                'max_drawdown': max_dd,
                'total_return': final_equity / 10000 - 1
            })
        
        # Calculate percentiles
        final_equities = [r['final_equity'] for r in simulation_results]
        drawdowns = [r['max_drawdown'] for r in simulation_results]
        
        summary = {
            'num_simulations': num_simulations,
            'equity_percentiles': {
                '5th': np.percentile(final_equities, 5),
                '25th': np.percentile(final_equities, 25),
                '50th': np.percentile(final_equities, 50),
                '75th': np.percentile(final_equities, 75),
                '95th': np.percentile(final_equities, 95)
            },
            'drawdown_percentiles': {
                '5th': np.percentile(drawdowns, 5),
                '25th': np.percentile(drawdowns, 25),
                '50th': np.percentile(drawdowns, 50),
                '75th': np.percentile(drawdowns, 75),
                '95th': np.percentile(drawdowns, 95)
            },
            'probability_positive': sum(1 for r in simulation_results if r['total_return'] > 0) / num_simulations
        }
        
        self.logger.info(f"Monte Carlo simulation completed: {summary}")
        return summary
    
    def multi_symbol_test(self, symbols: List[str]) -> Dict[str, Any]:
        """Test strategy across multiple symbols."""
        self.logger.info(f"Starting multi-symbol test for {symbols}")
        
        results = {}
        
        for symbol in symbols:
            self.logger.info(f"Testing symbol: {symbol}")
            
            # Temporarily change symbol in config
            original_symbol = self.config.symbol
            self.config.symbol = symbol
            
            try:
                engine = BacktestEngine(self.strategy, self.config)
                result = engine.run_backtest('2023-01-01', '2023-03-31')
                
                results[symbol] = {
                    'trades': result['trades'],
                    'final_equity': result['final_equity'],
                    'total_return': result['final_equity'] / 10000 - 1
                }
            except Exception as e:
                self.logger.error(f"Error testing {symbol}: {e}")
                results[symbol] = {'error': str(e)}
            finally:
                # Restore original symbol
                self.config.symbol = original_symbol
        
        # Calculate cross-symbol metrics
        valid_results = {k: v for k, v in results.items() if 'error' not in v}
        if valid_results:
            returns = [r['total_return'] for r in valid_results.values()]
            summary = {
                'symbols_tested': len(symbols),
                'successful_tests': len(valid_results),
                'avg_return': np.mean(returns),
                'return_std': np.std(returns),
                'min_return': np.min(returns),
                'max_return': np.max(returns),
                'results': results
            }
        else:
            summary = {'error': 'No successful symbol tests'}
        
        self.logger.info(f"Multi-symbol test completed: {summary}")
        return summary
    
    def parameter_sensitivity_analysis(self) -> Dict[str, Any]:
        """Analyze sensitivity to key parameters."""
        self.logger.info("Starting parameter sensitivity analysis")
        
        # Parameter ranges to test
        ema_ranges = [15, 20, 25]
        atr_sl_ranges = [1.5, 2.0, 2.5]
        atr_tp_ranges = [2.5, 3.0, 3.5]
        
        results = []
        
        for ema in ema_ranges:
            for atr_sl in atr_sl_ranges:
                for atr_tp in atr_tp_ranges:
                    # Temporarily modify config
                    original_sl = self.config.atr_multiplier_sl
                    original_tp = self.config.atr_multiplier_tp
                    
                    self.config.atr_multiplier_sl = atr_sl
                    self.config.atr_multiplier_tp = atr_tp
                    
                    try:
                        engine = BacktestEngine(self.strategy, self.config)
                        result = engine.run_backtest('2023-01-01', '2023-02-28')
                        
                        results.append({
                            'ema_period': ema,
                            'atr_sl_mult': atr_sl,
                            'atr_tp_mult': atr_tp,
                            'trades': result['trades'],
                            'final_equity': result['final_equity'],
                            'total_return': result['final_equity'] / 10000 - 1
                        })
                    except Exception as e:
                        self.logger.error(f"Error in parameter test: {e}")
                    finally:
                        # Restore original values
                        self.config.atr_multiplier_sl = original_sl
                        self.config.atr_multiplier_tp = original_tp
        
        # Find best parameters
        if results:
            best_result = max(results, key=lambda x: x['total_return'])
            summary = {
                'total_combinations': len(results),
                'best_parameters': {
                    'ema_period': best_result['ema_period'],
                    'atr_sl_mult': best_result['atr_sl_mult'],
                    'atr_tp_mult': best_result['atr_tp_mult']
                },
                'best_return': best_result['total_return'],
                'all_results': results
            }
        else:
            summary = {'error': 'No parameter combinations tested successfully'}
        
        self.logger.info(f"Parameter sensitivity analysis completed: {summary}")
        return summary
    
    def save_report(self, results: Dict[str, Any], filename: str = 'robustness_report.json') -> None:
        """Save robustness results to JSON file."""
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        self.logger.info(f"Robustness report saved to {filename}")