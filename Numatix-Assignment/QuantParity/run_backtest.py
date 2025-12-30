"""
Run backtest example.
"""
from src.backtesting.backtest import BacktestEngine
from src.backtesting.analyzer import Analyzer
from src.strategy.multi_tf import MultiTimeframeStrategy
from config.config import Config

def main():
    # Initialize components
    config = Config()
    strategy = MultiTimeframeStrategy(config)
    engine = BacktestEngine(strategy, config)
    
    # Run backtest
    print("Starting backtest...")
    results = engine.run_backtest('2023-01-01', '2023-03-31')
    print(f"Backtest completed: {results}")
    
    # Analyze results
    print("Analyzing results...")
    analyzer = Analyzer()
    metrics = analyzer.analyze_trades('data/backtest_trades.csv', backtest_summary=results)
    
    print("\n=== PERFORMANCE METRICS ===")
    for key, value in metrics.items():
        print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
    
    # Plot equity curve
    analyzer.plot_equity_curve()

if __name__ == "__main__":
    main()