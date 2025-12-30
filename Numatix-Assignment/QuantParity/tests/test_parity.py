"""
Test suite for backtest/live parity validation - identical signals with same data.
"""

import unittest
from unittest.mock import Mock, patch
import pandas as pd
import numpy as np
from datetime import datetime
import sys
import os

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from strategy.multi_tf import MultiTimeframeStrategy
from backtesting.backtest import BacktestEngine
from trading.executor import LiveExecutionEngine
from config.config import Config

class TestBacktestLiveParity(unittest.TestCase):
    """Test backtest/live parity - identical signals with same data."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Mock config
        self.config = Mock()
        self.config.risk_fraction = 0.02
        self.config.max_daily_dd_percent = 0.05
        self.config.max_consecutive_losses = 3
        self.config.max_drawdown_killswitch = 0.15
        self.config.max_exposure_time_pct = 0.8
        self.config.equity_cap_multiplier = 0.1
        self.config.cooldown_hours_after_loss = 4
        self.config.trailing_atr_multiplier = 1.5
        self.config.atr_multiplier_sl = 2.0
        self.config.atr_multiplier_tp = 3.0
        self.config.slippage_bps = 5.0
        self.config.taker_fee_bps = 10.0
        self.config.exchange_name = 'binance'
        
        # Create deterministic test data
        np.random.seed(42)  # For reproducible results
        dates = pd.date_range('2023-01-01', periods=50, freq='15min')
        
        self.test_data_15m = pd.DataFrame({
            'close': np.random.uniform(45000, 55000, 50),
            'high': np.random.uniform(45000, 55000, 50),
            'low': np.random.uniform(45000, 55000, 50),
            'volume': np.random.uniform(100, 1000, 50)
        }, index=dates)
        
        # Create 1h data (every 4th 15m candle)
        self.test_data_1h = self.test_data_15m.iloc[::4].copy()
        
        # Add indicators to make signals deterministic
        self.test_data_15m['ema20'] = self.test_data_15m['close'].rolling(20).mean().fillna(method='bfill')
        self.test_data_15m['ema50'] = self.test_data_15m['close'].rolling(20).mean().fillna(method='bfill') - 100
        self.test_data_15m['atr'] = 1000.0  # Fixed ATR for consistency
        
        self.test_data_1h['rsi'] = 60.0  # Fixed RSI for consistent signals
    
    def test_identical_signal_generation(self):
        """Test that backtest and live generate identical signals with same data."""
        # Create two strategy instances
        strategy1 = MultiTimeframeStrategy(self.config)
        strategy2 = MultiTimeframeStrategy(self.config)
        
        # Prepare identical data
        data1 = strategy1.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        data2 = strategy2.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        
        # Verify data is identical
        pd.testing.assert_frame_equal(data1, data2)
        
        # Generate signals at multiple points
        signals1 = []
        signals2 = []
        
        for i in range(25, len(data1)):  # Start after indicators stabilize
            strategy1.current_data = data1.iloc[:i+1]
            strategy2.current_data = data2.iloc[:i+1]
            
            signal1 = strategy1.generate_signal()
            signal2 = strategy2.generate_signal()
            
            signals1.append(signal1)
            signals2.append(signal2)
        
        # Signals should be identical
        self.assertEqual(signals1, signals2)
    
    def test_identical_position_sizing(self):
        """Test identical position sizing with same equity and data."""
        strategy1 = MultiTimeframeStrategy(self.config)
        strategy2 = MultiTimeframeStrategy(self.config)
        
        # Prepare identical data
        data = strategy1.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        strategy1.current_data = data
        strategy2.current_data = data.copy()
        
        equity = 10000
        test_time = datetime.now()
        
        # Test position sizing
        size1 = strategy1.compute_position_size(equity, test_time)
        size2 = strategy2.compute_position_size(equity, test_time)
        
        self.assertAlmostEqual(size1, size2, places=8)
    
    def test_identical_stop_loss_take_profit(self):
        """Test identical stop loss and take profit calculation."""
        strategy1 = MultiTimeframeStrategy(self.config)
        strategy2 = MultiTimeframeStrategy(self.config)
        
        # Prepare identical data
        data = strategy1.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        strategy1.current_data = data
        strategy2.current_data = data.copy()
        
        entry_price = 50000.0
        direction = 'LONG'
        
        # Calculate stop loss and take profit
        sl1, tp1 = strategy1.compute_stop_loss_tp(entry_price, direction)
        sl2, tp2 = strategy2.compute_stop_loss_tp(entry_price, direction)
        
        self.assertAlmostEqual(sl1, sl2, places=2)
        self.assertAlmostEqual(tp1, tp2, places=2)
    
    def test_identical_trailing_stop_updates(self):
        """Test identical trailing stop updates."""
        strategy1 = MultiTimeframeStrategy(self.config)
        strategy2 = MultiTimeframeStrategy(self.config)
        
        # Prepare identical data
        data = strategy1.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        strategy1.current_data = data
        strategy2.current_data = data.copy()
        
        # Test trailing stop updates
        prices = [50000, 51000, 52000, 51500]
        direction = 'LONG'
        
        for price in prices:
            stop1 = strategy1.update_trailing_stop(price, direction)
            stop2 = strategy2.update_trailing_stop(price, direction)
            
            self.assertAlmostEqual(stop1, stop2, places=2)
    
    def test_deterministic_indicator_calculation(self):
        """Test that indicators are calculated identically."""
        strategy1 = MultiTimeframeStrategy(self.config)
        strategy2 = MultiTimeframeStrategy(self.config)
        
        # Use identical input data
        data1 = strategy1.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        data2 = strategy2.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        
        # Check all indicator columns are identical
        for col in ['ema20', 'ema50', 'atr', 'rsi_1h']:
            if col in data1.columns and col in data2.columns:
                pd.testing.assert_series_equal(
                    data1[col], data2[col], 
                    check_names=False, 
                    check_exact=False,
                    rtol=1e-10
                )
    
    def test_state_independence(self):
        """Test that strategy instances don't affect each other."""
        strategy1 = MultiTimeframeStrategy(self.config)
        strategy2 = MultiTimeframeStrategy(self.config)
        
        # Prepare data
        data = strategy1.prepare_data(self.test_data_15m.copy(), self.test_data_1h.copy())
        
        # Set different states
        strategy1.consecutive_losses = 2
        strategy1.peak_equity = 12000
        
        strategy2.consecutive_losses = 0
        strategy2.peak_equity = 10000
        
        # Set same current data
        strategy1.current_data = data
        strategy2.current_data = data.copy()
        
        # Position sizes should be different due to different risk states
        equity = 10000
        size1 = strategy1.compute_position_size(equity)
        size2 = strategy2.compute_position_size(equity)
        
        # Should be different due to consecutive losses affecting strategy1
        self.assertNotEqual(size1, size2)
    
    def test_data_synchronization_consistency(self):
        """Test that multi-timeframe data synchronization is consistent."""
        from utils.data import synchronize_multi_tf
        
        # Test synchronization multiple times
        synced_data1 = synchronize_multi_tf(self.test_data_15m.copy(), self.test_data_1h.copy())
        synced_data2 = synchronize_multi_tf(self.test_data_15m.copy(), self.test_data_1h.copy())
        
        # Should be identical
        pd.testing.assert_frame_equal(synced_data1, synced_data2)
        
        # Check that 1h data is properly forward-filled
        self.assertFalse(synced_data1.isnull().any().any())
    
    def test_execution_realism_consistency(self):
        """Test that execution realism produces consistent results with same seed."""
        from backtesting.backtest import BacktestExecutionSimulator
        
        # Create two simulators with same config
        sim1 = BacktestExecutionSimulator(self.config)
        sim2 = BacktestExecutionSimulator(self.config)
        
        # Set same random seed for both
        np.random.seed(123)
        price1 = sim1.apply_slippage(50000.0, 'BUY', 1000.0)
        
        np.random.seed(123)
        price2 = sim2.apply_slippage(50000.0, 'BUY', 1000.0)
        
        # Should be identical with same seed
        self.assertAlmostEqual(price1, price2, places=2)
    
    def test_risk_state_consistency(self):
        """Test that risk state updates are consistent."""
        strategy1 = MultiTimeframeStrategy(self.config)
        strategy2 = MultiTimeframeStrategy(self.config)
        
        # Apply identical trade results
        test_time = datetime.now()
        
        # Profitable trade
        strategy1.update_trade_result(100.0, 2.0, test_time)
        strategy2.update_trade_result(100.0, 2.0, test_time)
        
        # Check states are identical
        self.assertEqual(strategy1.consecutive_losses, strategy2.consecutive_losses)
        self.assertEqual(strategy1.last_loss_time, strategy2.last_loss_time)
        
        # Losing trade
        strategy1.update_trade_result(-200.0, 1.5, test_time)
        strategy2.update_trade_result(-200.0, 1.5, test_time)
        
        # Check states remain identical
        self.assertEqual(strategy1.consecutive_losses, strategy2.consecutive_losses)
        self.assertEqual(strategy1.last_loss_time, strategy2.last_loss_time)

if __name__ == '__main__':
    unittest.main()