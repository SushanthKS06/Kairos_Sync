import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import pandas as pd
from datetime import datetime, timedelta
from config.config import Config
from src.core.strategy_multi_tf import MultiTimeframeStrategy
from src.data.data_loader import DataLoader
from src.execution.executor_backtest import BacktestExecutor
from src.utils.logger import TradingLogger
from src.utils.csv_writer import CSVWriter

class BacktestRunner:
    """Runs backtesting simulation"""
    
    def __init__(self):
        self.config = Config()
        self.strategy = MultiTimeframeStrategy(self.config)
        self.executor = BacktestExecutor(self.config)
        self.logger = TradingLogger("BACKTEST")
        self.csv_writer = CSVWriter(self.config.BACKTEST_TRADES_FILE)
        
    def run(self, start_date: str = "2024-01-01", end_date: str = "2024-01-31"):
        """Run backtest simulation"""
        self.logger.info(f"Starting backtest from {start_date} to {end_date}")
        
        # Load historical data
        data_loader = DataLoader(self.config.SYMBOL, start_date, end_date)
        historical_data = data_loader.load_data()
        
        # Initialize strategy
        self.strategy.initialize(historical_data)
        self.logger.info("Strategy initialized with historical data")
        
        # Process bars sequentially
        trade_count = 0
        for timestamp, bar_data in data_loader.get_bar_iterator():
            self.logger.debug(f"Processing bar at {timestamp}")
            
            # Update executor with current price
            if '15m' in bar_data:
                self.executor.set_current_price(bar_data['15m']['close'])
                
            # Generate trade intent
            trade_intent = self.strategy.on_bar(timestamp, bar_data)
            
            if trade_intent is not None:
                self.logger.info(f"Trade intent: {trade_intent.action} {trade_intent.symbol} at {trade_intent.timestamp}")
                
                # Execute trade
                execution_result = self.executor.execute_trade(trade_intent)
                
                # Log trade
                self.csv_writer.write_trade(execution_result)
                trade_count += 1
                
                self.logger.info(f"Trade executed: {execution_result}")
                
        self.logger.info(f"Backtest completed. Total trades: {trade_count}")
        
if __name__ == "__main__":
    runner = BacktestRunner()
    runner.run()