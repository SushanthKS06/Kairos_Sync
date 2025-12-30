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
    
    def macro_regime_replay_test(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Test strategy under different macro regimes using volatility proxies."""
        self.logger.info("Starting macro regime replay test")
        
        # Define volatility regimes (using BTC/ETH volatility as proxy)
        regimes = {
            'low_vol': {'vol_multiplier': 0.5, 'description': 'Low volatility regime'},
            'normal_vol': {'vol_multiplier': 1.0, 'description': 'Normal volatility regime'},
            'high_vol': {'vol_multiplier': 2.0, 'description': 'High volatility regime'},
            'crisis_vol': {'vol_multiplier': 4.0, 'description': 'Crisis volatility regime'}
        }
        
        results = {}
        
        for regime_name, regime_config in regimes.items():
            self.logger.info(f"Testing {regime_config['description']}")
            
            # Temporarily modify config for this regime
            original_vol_mult = self.config.volatility_slippage_multiplier
            self.config.volatility_slippage_multiplier *= regime_config['vol_multiplier']
            
            try:
                engine = BacktestEngine(self.strategy, self.config)
                result = engine.run_backtest(start_date, end_date)
                
                results[regime_name] = {
                    'regime': regime_config['description'],
                    'vol_multiplier': regime_config['vol_multiplier'],
                    'trades': result['trades'],
                    'final_equity': result['final_equity'],
                    'total_return': result.get('total_return', 0),
                    'total_fees': result.get('total_fees', 0),
                    'total_slippage_cost': result.get('total_slippage_cost', 0)
                }
            except Exception as e:
                self.logger.error(f"Error in {regime_name} regime test: {e}")
                results[regime_name] = {'error': str(e)}
            finally:
                # Restore original config
                self.config.volatility_slippage_multiplier = original_vol_mult
        
        # Calculate regime comparison metrics
        valid_results = {k: v for k, v in results.items() if 'error' not in v}
        if len(valid_results) > 1:
            returns = [r['total_return'] for r in valid_results.values()]
            regime_stability = 1 - (np.std(returns) / np.mean(returns)) if np.mean(returns) != 0 else 0
            
            summary = {
                'regimes_tested': len(regimes),
                'successful_tests': len(valid_results),
                'regime_stability_score': max(0, regime_stability),  # 0-1 score
                'best_regime': max(valid_results.keys(), key=lambda k: valid_results[k]['total_return']),
                'worst_regime': min(valid_results.keys(), key=lambda k: valid_results[k]['total_return']),
                'results': results
            }
        else:
            summary = {'error': 'Insufficient valid regime tests'}
        
        self.logger.info(f"Macro regime replay test completed: {summary}")
        return summary
    
    def volume_shock_simulation(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Simulate volume shocks with widened slippage and reduced liquidity."""
        self.logger.info("Starting volume shock simulation")
        
        # Define shock scenarios
        shock_scenarios = {
            'normal': {'slippage_mult': 1.0, 'description': 'Normal market conditions'},
            'mild_shock': {'slippage_mult': 2.0, 'description': 'Mild volume shock'},
            'severe_shock': {'slippage_mult': 5.0, 'description': 'Severe volume shock'},
            'extreme_shock': {'slippage_mult': 10.0, 'description': 'Extreme volume shock'}
        }
        
        results = {}
        
        for scenario_name, scenario_config in shock_scenarios.items():
            self.logger.info(f"Testing {scenario_config['description']}")
            
            # Temporarily modify slippage for this scenario
            original_slippage = self.config.slippage_bps
            self.config.slippage_bps *= scenario_config['slippage_mult']
            
            try:
                engine = BacktestEngine(self.strategy, self.config)
                result = engine.run_backtest(start_date, end_date)
                
                results[scenario_name] = {
                    'scenario': scenario_config['description'],
                    'slippage_multiplier': scenario_config['slippage_mult'],
                    'trades': result['trades'],
                    'final_equity': result['final_equity'],
                    'total_return': result.get('total_return', 0),
                    'total_slippage_cost': result.get('total_slippage_cost', 0),
                    'slippage_impact': result.get('total_slippage_cost', 0) / 10000  # As fraction of starting equity
                }
            except Exception as e:
                self.logger.error(f"Error in {scenario_name} shock test: {e}")
                results[scenario_name] = {'error': str(e)}
            finally:
                # Restore original config
                self.config.slippage_bps = original_slippage
        
        # Calculate shock resilience metrics
        valid_results = {k: v for k, v in results.items() if 'error' not in v}
        if len(valid_results) > 1:
            normal_return = valid_results.get('normal', {}).get('total_return', 0)
            shock_returns = [v['total_return'] for k, v in valid_results.items() if k != 'normal']
            
            if shock_returns:
                avg_shock_return = np.mean(shock_returns)
                shock_resilience = avg_shock_return / normal_return if normal_return != 0 else 0
            else:
                shock_resilience = 0
            
            summary = {
                'scenarios_tested': len(shock_scenarios),
                'successful_tests': len(valid_results),
                'shock_resilience_score': max(0, shock_resilience),  # Ratio of shock performance to normal
                'normal_return': normal_return,
                'avg_shock_return': avg_shock_return if shock_returns else 0,
                'results': results
            }
        else:
            summary = {'error': 'Insufficient valid shock tests'}
        
        self.logger.info(f"Volume shock simulation completed: {summary}")
        return summary
    
    def price_gap_injection_test(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Inject price gaps to simulate weekend shocks and FOMC-like events."""
        self.logger.info("Starting price gap injection test")
        
        # This is a simplified implementation - in practice, you'd modify the actual price data
        # For now, we'll simulate the impact by adjusting slippage during "gap events"
        
        gap_scenarios = {
            'no_gaps': {'gap_frequency': 0, 'gap_size': 0, 'description': 'No price gaps'},
            'weekend_gaps': {'gap_frequency': 0.1, 'gap_size': 0.02, 'description': 'Weekend price gaps'},
            'fomc_gaps': {'gap_frequency': 0.05, 'gap_size': 0.05, 'description': 'FOMC-style gaps'},
            'flash_crash': {'gap_frequency': 0.02, 'gap_size': 0.10, 'description': 'Flash crash events'}
        }
        
        results = {}
        
        for scenario_name, scenario_config in gap_scenarios.items():
            self.logger.info(f"Testing {scenario_config['description']}")
            
            # Simulate gap impact by temporarily increasing slippage
            # In a real implementation, you'd modify the actual price data
            gap_slippage_multiplier = 1 + (scenario_config['gap_size'] * 10)  # Convert gap to slippage impact
            
            original_slippage = self.config.slippage_bps
            self.config.slippage_bps *= gap_slippage_multiplier
            
            try:
                engine = BacktestEngine(self.strategy, self.config)
                result = engine.run_backtest(start_date, end_date)
                
                results[scenario_name] = {
                    'scenario': scenario_config['description'],
                    'gap_frequency': scenario_config['gap_frequency'],
                    'gap_size': scenario_config['gap_size'],
                    'trades': result['trades'],
                    'final_equity': result['final_equity'],
                    'total_return': result.get('total_return', 0),
                    'gap_impact_estimate': scenario_config['gap_size'] * scenario_config['gap_frequency']
                }
            except Exception as e:
                self.logger.error(f"Error in {scenario_name} gap test: {e}")
                results[scenario_name] = {'error': str(e)}
            finally:
                # Restore original config
                self.config.slippage_bps = original_slippage
        
        # Calculate gap resilience metrics
        valid_results = {k: v for k, v in results.items() if 'error' not in v}
        if len(valid_results) > 1:
            no_gap_return = valid_results.get('no_gaps', {}).get('total_return', 0)
            gap_returns = [v['total_return'] for k, v in valid_results.items() if k != 'no_gaps']
            
            if gap_returns:
                avg_gap_return = np.mean(gap_returns)
                gap_resilience = avg_gap_return / no_gap_return if no_gap_return != 0 else 0
            else:
                gap_resilience = 0
            
            summary = {
                'scenarios_tested': len(gap_scenarios),
                'successful_tests': len(valid_results),
                'gap_resilience_score': max(0, gap_resilience),
                'no_gap_return': no_gap_return,
                'avg_gap_return': avg_gap_return if gap_returns else 0,
                'worst_gap_scenario': min(valid_results.keys(), key=lambda k: valid_results[k]['total_return']) if valid_results else None,
                'results': results
            }
        else:
            summary = {'error': 'Insufficient valid gap tests'}
        
        self.logger.info(f"Price gap injection test completed: {summary}")
        return summary
    
    def comprehensive_stress_test_suite(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Run comprehensive stress test suite combining all scenarios."""
        self.logger.info("Starting comprehensive stress test suite")
        
        stress_results = {}
        
        # Run all stress tests
        try:
            stress_results['macro_regime'] = self.macro_regime_replay_test(start_date, end_date)
        except Exception as e:
            stress_results['macro_regime'] = {'error': str(e)}
        
        try:
            stress_results['volume_shock'] = self.volume_shock_simulation(start_date, end_date)
        except Exception as e:
            stress_results['volume_shock'] = {'error': str(e)}
        
        try:
            stress_results['price_gaps'] = self.price_gap_injection_test(start_date, end_date)
        except Exception as e:
            stress_results['price_gaps'] = {'error': str(e)}
        
        # Calculate overall stress resilience score
        resilience_scores = []
        
        for test_name, test_result in stress_results.items():
            if 'error' not in test_result:
                if 'regime_stability_score' in test_result:
                    resilience_scores.append(test_result['regime_stability_score'])
                elif 'shock_resilience_score' in test_result:
                    resilience_scores.append(test_result['shock_resilience_score'])
                elif 'gap_resilience_score' in test_result:
                    resilience_scores.append(test_result['gap_resilience_score'])
        
        overall_resilience = np.mean(resilience_scores) if resilience_scores else 0
        
        summary = {
            'overall_resilience_score': overall_resilience,
            'tests_completed': len([r for r in stress_results.values() if 'error' not in r]),
            'tests_failed': len([r for r in stress_results.values() if 'error' in r]),
            'resilience_grade': self._grade_resilience(overall_resilience),
            'stress_test_results': stress_results
        }
        
        self.logger.info(f"Comprehensive stress test suite completed: {summary}")
        return summary
    
    def _grade_resilience(self, score: float) -> str:
        """Grade resilience score."""
        if score >= 0.8:
            return 'A - Excellent'
        elif score >= 0.6:
            return 'B - Good'
        elif score >= 0.4:
            return 'C - Fair'
        elif score >= 0.2:
            return 'D - Poor'
        else:
            return 'F - Failing'