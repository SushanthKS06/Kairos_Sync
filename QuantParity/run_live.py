"""
Run live trading example.
"""

from src.trading.executor import LiveExecutionEngine
from src.strategy.multi_tf import MultiTimeframeStrategy
from config.config import Config

def main():
    # Initialize components
    config = Config()
    strategy = MultiTimeframeStrategy(config)
    executor = LiveExecutionEngine(strategy, config)
    
    print("Starting live trading...")
    print("Press Ctrl+C to stop")
    
    try:
        executor.run()
    except KeyboardInterrupt:
        print("\nLive trading stopped by user")

if __name__ == "__main__":
    main()