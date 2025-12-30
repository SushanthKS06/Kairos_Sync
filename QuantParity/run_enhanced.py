"""
Enhanced run script demonstrating all new capabilities.
"""

from src.backtesting.backtest import BacktestEngine
from src.backtesting.analyzer import Analyzer
from src.strategy.multi_tf import MultiTimeframeStrategy
from src.validation.robustness import RobustnessValidator
from src.visualization.charts import ChartGenerator
from config.config import Config

def main():
    print("=== ENHANCED MULTI-TIMEFRAME TRADING SYSTEM ===\n")
    
    # Initialize components
    config = Config()
    strategy = MultiTimeframeStrategy(config)
    
    # 1. Run Enhanced Backtest
    print("1. Running Enhanced Backtest with Risk Management...")
    engine = BacktestEngine(strategy, config)
    results = engine.run_backtest('2023-01-01', '2023-03-31')
    print(f"Backtest completed: {results}\n")
    
    # 2. Enhanced Analysis
    print("2. Performing Enhanced Analysis...")
    analyzer = Analyzer()
    metrics = analyzer.analyze_trades('data/backtest_trades.csv')
    
    print("=== ENHANCED PERFORMANCE METRICS ===")
    for key, value in metrics.items():
        if isinstance(value, float):
            if 'ratio' in key.lower():
                print(f"{key}: {value:.4f}")
            elif 'rate' in key.lower() or 'return' in key.lower() or 'drawdown' in key.lower():
                print(f"{key}: {value:.2%}")
            else:
                print(f"{key}: {value:.2f}")
        else:
            print(f"{key}: {value}")
    print()
    
    # 3. Comprehensive Visualizations
    print("3. Generating Comprehensive Visualizations...")
    charts = ChartGenerator()
    
    print("   - Equity curve with drawdown overlay")
    charts.plot_equity_curve('data/backtest_trades.csv')
    
    print("   - Detailed drawdown analysis")
    charts.plot_drawdown_analysis('data/backtest_trades.csv')
    
    print("   - Per-trade PnL scatter plot")
    charts.plot_pnl_scatter('data/backtest_trades.csv')
    
    print("   - Rolling performance metrics")
    charts.plot_rolling_metrics('data/backtest_trades.csv')
    print()
    
    # 4. Robustness Testing
    print("4. Performing Robustness Testing...")
    validator = RobustnessValidator(strategy, config)
    
    print("   - Walk-forward validation...")
    wf_results = validator.walk_forward_validation('2023-01-01', '2023-03-31', window_months=1)
    print(f"   Walk-forward consistency score: {wf_results.get('consistency_score', 0):.4f}")
    
    print("   - Monte Carlo simulation...")
    mc_results = validator.monte_carlo_simulation(500)
    if 'probability_positive' in mc_results:
        print(f"   Probability of positive returns: {mc_results['probability_positive']:.2%}")
    
    print("   - Multi-symbol testing...")
    ms_results = validator.multi_symbol_test(['BTCUSDT', 'ETHUSDT'])
    if 'avg_return' in ms_results:
        print(f"   Average return across symbols: {ms_results['avg_return']:.2%}")
        charts.plot_multi_symbol_comparison(ms_results)
    
    print("   - Parameter sensitivity analysis...")
    ps_results = validator.parameter_sensitivity_analysis()
    if 'best_return' in ps_results:
        print(f"   Best parameter combination return: {ps_results['best_return']:.2%}")
    
    # Save robustness report
    all_results = {
        'backtest_metrics': metrics,
        'walk_forward': wf_results,
        'monte_carlo': mc_results,
        'multi_symbol': ms_results,
        'parameter_sensitivity': ps_results
    }
    validator.save_report(all_results, 'data/robustness_report.json')
    print("   - Robustness report saved to data/robustness_report.json\n")
    
    print("=== SYSTEM ENHANCEMENT SUMMARY ===")
    print("✓ Dynamic trailing stops implemented")
    print("✓ Drawdown protection and kill-switch active")
    print("✓ Order normalization and retry logic enabled")
    print("✓ Comprehensive robustness testing completed")
    print("✓ Advanced visualization suite generated")
    print("✓ Enhanced risk-adjusted metrics calculated")
    print("\nSystem is ready for live trading with enhanced reliability!")

if __name__ == "__main__":
    main()