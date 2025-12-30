import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import time
import pandas as pd
from datetime import datetime
from config.config import Config
from src.core.strategy_multi_tf import MultiTimeframeStrategy
from src.data.live_feed_binance import LiveBinanceFeed
from src.execution.executor_live_binance import LiveBinanceExecutor
from src.utils.logger import TradingLogger
from src.utils.csv_writer import CSVWriter

class LiveRunner:
    """Runs live trading continuously"""
    
    def __init__(self):
        self.config = Config()
        self.strategy = MultiTimeframeStrategy(self.config)
        self.executor = LiveBinanceExecutor(self.config)
        self.feed = LiveBinanceFeed(self.config.SYMBOL, self.config.BINANCE_TESTNET_URL)
        self.logger = TradingLogger("LIVE")
        self.csv_writer = CSVWriter(self.config.LIVE_TRADES_FILE)
        self.initialized = False
        
    def run(self):
        """Run live trading loop continuously"""
        self.logger.info("Starting live trading")
        
        try:
            # Initialize historical data once
            self.logger.info("Initializing historical data...")
            self.feed.initialize_historical_data(lookback_days=10)
            
            # Initialize strategy with historical data ONCE
            historical_data = self.feed.get_rolling_data()
            self.strategy.initialize(historical_data)
            self.initialized = True
            self.logger.info("Strategy initialized with historical data")
            
            # Log initial EMA state
            self.logger.info(f"Initial EMA state - 15m EMA20: {self.strategy.last_15m_ema20:.2f}, 15m EMA50: {self.strategy.last_15m_ema50:.2f}")
            
            iteration = 0
            # Run continuously - remove iteration limit for production
            while True:  # CRITICAL: Continuous execution for live trading
                iteration += 1
                self.logger.info(f"Live trading iteration {iteration}")
                
                # Get updated rolling data (this fetches new bars)
                rolling_data = self.feed.get_rolling_data()
                
                if rolling_data['15m'].empty:
                    self.logger.warning("No 15m data available")
                    time.sleep(60)
                    continue
                    
                self.logger.info(f"Processing with {len(rolling_data['15m'])} 15m bars, {len(rolling_data['1h'])} 1h bars")
                
                # Log current EMA state before processing
                if self.strategy.last_15m_ema20 and self.strategy.last_15m_ema50:
                    self.logger.debug(f"Current EMA state - 15m EMA20: {self.strategy.last_15m_ema20:.2f}, 15m EMA50: {self.strategy.last_15m_ema50:.2f}")
                
                # Generate trade intent using full historical data
                try:
                    trade_intent = self.strategy.on_historical_data(rolling_data)
                    
                    if trade_intent is not None:
                        self.logger.info(f"Live trade intent: {trade_intent.action} {trade_intent.symbol} at {trade_intent.timestamp}")
                        
                        # Execute trade
                        execution_result = self.executor.execute_trade(trade_intent)
                        
                        # Log trade
                        self.csv_writer.write_trade(execution_result)
                        
                        self.logger.info(f"Live trade executed: {execution_result}")
                    else:
                        self.logger.debug("No trade intent generated")
                        
                except Exception as e:
                    self.logger.error(f"Error in strategy processing: {e}")
                    import traceback
                    self.logger.error(traceback.format_exc())
                    
                # Log updated EMA state after processing
                if self.strategy.last_15m_ema20 and self.strategy.last_15m_ema50:
                    self.logger.debug(f"Updated EMA state - 15m EMA20: {self.strategy.last_15m_ema20:.2f}, 15m EMA50: {self.strategy.last_15m_ema50:.2f}")
                    
                time.sleep(60)  # Wait 1 minute between iterations
                
        except KeyboardInterrupt:
            self.logger.info("Live trading stopped by user")
        except Exception as e:
            self.logger.error(f"Live trading error: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
        
if __name__ == "__main__":
    runner = LiveRunner()
    runner.run()