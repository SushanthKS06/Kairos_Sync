"""
Test suite for risk management validation - kill switches, exposure caps, drawdown controls.
"""

import unittest
from unittest.mock import Mock, patch
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from strategy.multi_tf import MultiTimeframeStrategy
from config.config import Config

class TestRiskManagement(unittest.TestCase):
    """Test risk management controls and kill switches."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Mock config with risk parameters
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
        
        # Create sample data
        dates = pd.date_range('2023-01-01', periods=100, freq='15min')
        self.sample_data = pd.DataFrame({
            'close': np.random.uniform(45000, 55000, 100),
            'high': np.random.uniform(45000, 55000, 100),
            'low': np.random.uniform(45000, 55000, 100),
            'volume': np.random.uniform(100, 1000, 100),
            'ema20': np.random.uniform(45000, 55000, 100),
            'ema50': np.random.uniform(45000, 55000, 100),
            'atr': np.random.uniform(500, 1500, 100),
            'rsi_1h': np.random.uniform(30, 70, 100)
        }, index=dates)
        
        self.strategy = MultiTimeframeStrategy(self.config)
        self.strategy.current_data = self.sample_data
    
    def test_drawdown_kill_switch(self):
        """Test maximum drawdown kill switch."""
        equity = 10000
        
        # Set peak equity
        self.strategy.peak_equity = 12000
        
        # Test normal operation (below kill switch threshold)
        size = self.strategy.compute_position_size(equity)
        self.assertGreater(size, 0)
        
        # Test kill switch activation (above threshold)
        equity_with_large_dd = 8000  # 33% drawdown from peak
        size = self.strategy.compute_position_size(equity_with_large_dd)
        self.assertEqual(size, 0)  # Should return 0 (no position)
    
    def test_daily_drawdown_limit(self):
        """Test daily drawdown limit."""
        # Set daily start equity
        self.strategy.daily_start_equity = 10000
        
        # Test normal operation
        current_equity = 9800  # 2% daily drawdown
        size = self.strategy.compute_position_size(current_equity)
        self.assertGreater(size, 0)
        
        # Test daily limit exceeded
        current_equity = 9400  # 6% daily drawdown (exceeds 5% limit)
        size = self.strategy.compute_position_size(current_equity)
        self.assertEqual(size, 0)
    
    def test_consecutive_losses_throttling(self):
        """Test position size reduction after consecutive losses."""
        equity = 10000
        
        # Test normal operation (no consecutive losses)
        self.strategy.consecutive_losses = 0
        normal_size = self.strategy.compute_position_size(equity)
        
        # Test after consecutive losses
        self.strategy.consecutive_losses = 3
        reduced_size = self.strategy.compute_position_size(equity)
        
        # Size should be reduced
        self.assertLess(reduced_size, normal_size)
        self.assertAlmostEqual(reduced_size, normal_size * 0.5, places=6)
    
    def test_exposure_time_throttling(self):
        """Test exposure time throttling."""
        equity = 10000
        
        # Set exposure tracking
        self.strategy.total_exposure_time = 80  # 80 hours
        self.strategy.total_elapsed_time = 90   # 90 hours (88.9% exposure)
        
        # Should block new positions (exceeds 80% limit)
        size = self.strategy.compute_position_size(equity)
        self.assertEqual(size, 0)
        
        # Test normal exposure
        self.strategy.total_exposure_time = 60  # 60 hours
        self.strategy.total_elapsed_time = 90   # 90 hours (66.7% exposure)
        
        size = self.strategy.compute_position_size(equity)
        self.assertGreater(size, 0)
    
    def test_equity_cap_sizing(self):
        """Test equity cap position sizing."""
        equity = 10000
        current_price = 50000
        
        # Mock current data with specific price
        self.strategy.current_data.iloc[-1, self.strategy.current_data.columns.get_loc('close')] = current_price
        
        size = self.strategy.compute_position_size(equity)
        
        # Calculate maximum position value (10% of equity)
        max_position_value = equity * self.config.equity_cap_multiplier
        max_size_by_cap = max_position_value / current_price
        
        # Position size should not exceed equity cap
        self.assertLessEqual(size, max_size_by_cap)
    
    def test_cooldown_period(self):
        """Test cooldown period after large losses."""
        equity = 10000
        current_time = datetime.now()
        
        # Set recent large loss
        self.strategy.last_loss_time = current_time - timedelta(hours=2)
        self.strategy.peak_equity = 10000
        
        # Should block new positions (within cooldown period)
        size = self.strategy.compute_position_size(equity, current_time)
        self.assertEqual(size, 0)
        
        # Test after cooldown period
        self.strategy.last_loss_time = current_time - timedelta(hours=5)
        size = self.strategy.compute_position_size(equity, current_time)
        self.assertGreater(size, 0)
    
    def test_trailing_stop_tightening(self):
        """Test progressive trailing stop tightening."""
        current_price = 50000
        direction = 'LONG'
        
        # Initialize trailing stop
        initial_stop = self.strategy.update_trailing_stop(current_price, direction)
        
        # Price moves favorably
        improved_price = 52000
        tightened_stop = self.strategy.update_trailing_stop(improved_price, direction)
        
        # Stop should have moved up and tightened
        self.assertGreater(tightened_stop, initial_stop)
        
        # Calculate expected tightening
        atr = self.strategy.current_data.iloc[-1]['atr']
        price_improvement = improved_price - initial_stop
        if price_improvement > 0:
            tightening_factor = max(0.5, 1 - (price_improvement / atr) * 0.1)
            expected_distance = atr * self.config.trailing_atr_multiplier * tightening_factor
            expected_stop = improved_price - expected_distance
            
            self.assertAlmostEqual(tightened_stop, expected_stop, places=2)
    
    def test_trade_result_tracking(self):
        """Test trade result tracking and updates."""
        current_time = datetime.now()
        
        # Test profitable trade
        self.strategy.consecutive_losses = 2
        self.strategy.update_trade_result(100.0, 2.0, current_time)
        
        # Should reset consecutive losses
        self.assertEqual(self.strategy.consecutive_losses, 0)
        self.assertIsNone(self.strategy.last_loss_time)
        
        # Test losing trade
        self.strategy.peak_equity = 10000
        self.strategy.update_trade_result(-300.0, 1.5, current_time)  # Large loss > 2%
        
        # Should increment consecutive losses and set cooldown
        self.assertEqual(self.strategy.consecutive_losses, 1)
        self.assertEqual(self.strategy.last_loss_time, current_time)
    
    def test_risk_metrics_reporting(self):
        """Test risk metrics reporting."""
        # Set up risk state
        self.strategy.consecutive_losses = 2
        self.strategy.current_drawdown = 0.08
        self.strategy.total_exposure_time = 60
        self.strategy.total_elapsed_time = 100
        self.strategy.peak_equity = 12000
        self.strategy.last_loss_time = datetime.now()
        
        metrics = self.strategy.get_risk_metrics()
        
        # Verify metrics
        self.assertEqual(metrics['consecutive_losses'], 2)
        self.assertEqual(metrics['current_drawdown'], 0.08)
        self.assertEqual(metrics['exposure_ratio'], 0.6)
        self.assertEqual(metrics['peak_equity'], 12000)
        self.assertTrue(metrics['cooldown_active'])
        self.assertFalse(metrics['killswitch_triggered'])  # 8% < 15% threshold
    
    def test_drawdown_based_size_reduction(self):
        """Test position size reduction based on current drawdown."""
        equity = 10000
        
        # Set peak equity for drawdown calculation
        self.strategy.peak_equity = 12000
        
        # Test with significant drawdown (>5%)
        size_with_dd = self.strategy.compute_position_size(equity)  # 16.7% drawdown
        
        # Reset for comparison without drawdown
        self.strategy.peak_equity = equity  # No drawdown
        size_without_dd = self.strategy.compute_position_size(equity)
        
        # Size should be reduced with drawdown
        self.assertLess(size_with_dd, size_without_dd)

if __name__ == '__main__':
    unittest.main()