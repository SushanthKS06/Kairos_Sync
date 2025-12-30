"""
Test suite for fees and slippage validation - PnL deformation under execution costs.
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

from backtesting.backtest import BacktestEngine, BacktestExecutionSimulator
from strategy.multi_tf import MultiTimeframeStrategy
from config.config import Config

class TestFeesSlippageImpact(unittest.TestCase):
    """Test fees and slippage impact on PnL and strategy performance."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Mock config with different fee/slippage scenarios
        self.config_no_costs = Mock()
        self.config_no_costs.risk_fraction = 0.02
        self.config_no_costs.slippage_bps = 0.0  # No slippage
        self.config_no_costs.taker_fee_bps = 0.0  # No fees
        self.config_no_costs.volatility_slippage_multiplier = 1.0
        self.config_no_costs.max_daily_dd_percent = 0.1
        self.config_no_costs.max_consecutive_losses = 10
        self.config_no_costs.max_drawdown_killswitch = 0.5
        self.config_no_costs.max_exposure_time_pct = 1.0
        self.config_no_costs.equity_cap_multiplier = 1.0
        self.config_no_costs.cooldown_hours_after_loss = 0
        self.config_no_costs.trailing_atr_multiplier = 1.5
        self.config_no_costs.atr_multiplier_sl = 2.0
        self.config_no_costs.atr_multiplier_tp = 3.0
        
        self.config_with_costs = Mock()
        self.config_with_costs.risk_fraction = 0.02
        self.config_with_costs.slippage_bps = 10.0  # 10 bps slippage
        self.config_with_costs.taker_fee_bps = 10.0  # 10 bps fees
        self.config_with_costs.volatility_slippage_multiplier = 2.0
        self.config_with_costs.max_daily_dd_percent = 0.1
        self.config_with_costs.max_consecutive_losses = 10
        self.config_with_costs.max_drawdown_killswitch = 0.5
        self.config_with_costs.max_exposure_time_pct = 1.0
        self.config_with_costs.equity_cap_multiplier = 1.0
        self.config_with_costs.cooldown_hours_after_loss = 0
        self.config_with_costs.trailing_atr_multiplier = 1.5
        self.config_with_costs.atr_multiplier_sl = 2.0
        self.config_with_costs.atr_multiplier_tp = 3.0
        
        # Create test data with profitable scenario
        np.random.seed(42)
        dates = pd.date_range('2023-01-01', periods=20, freq='15min')
        
        # Create uptrending data for profitable trades
        base_prices = np.linspace(45000, 55000, 20)
        noise = np.random.normal(0, 100, 20)
        
        self.test_data_15m = pd.DataFrame({
            'close': base_prices + noise,
            'high': base_prices + noise + 50,
            'low': base_prices + noise - 50,
            'volume': np.random.uniform(100, 1000, 20)
        }, index=dates)
        
        self.test_data_1h = self.test_data_15m.iloc[::4].copy()
    
    def test_slippage_impact_on_entry_exit(self):
        """Test slippage impact on entry and exit prices."""
        sim_no_slip = BacktestExecutionSimulator(self.config_no_costs)
        sim_with_slip = BacktestExecutionSimulator(self.config_with_costs)
        
        entry_price = 50000.0
        atr = 1000.0
        
        # Test buy order slippage
        entry_no_slip = sim_no_slip.apply_slippage(entry_price, 'BUY', atr)
        entry_with_slip = sim_with_slip.apply_slippage(entry_price, 'BUY', atr)
        
        # With slippage should be higher (worse for buyer)
        self.assertGreaterEqual(entry_with_slip, entry_no_slip)
        
        # Test sell order slippage
        exit_price = 52000.0
        exit_no_slip = sim_no_slip.apply_slippage(exit_price, 'SELL', atr)
        exit_with_slip = sim_with_slip.apply_slippage(exit_price, 'SELL', atr)
        
        # With slippage should be lower (worse for seller)
        self.assertLessEqual(exit_with_slip, exit_no_slip)
    
    def test_fee_calculation_accuracy(self):
        """Test fee calculation accuracy."""
        sim = BacktestExecutionSimulator(self.config_with_costs)
        
        quantity = 1.0
        price = 50000.0
        
        fees = sim.calculate_fees(quantity, price)
        expected_fees = quantity * price * (self.config_with_costs.taker_fee_bps / 10000)
        
        self.assertAlmostEqual(fees, expected_fees, places=2)
        
        # Test with different quantities and prices
        test_cases = [
            (0.5, 45000.0),
            (2.0, 60000.0),
            (0.001, 50000.0)
        ]
        
        for qty, prc in test_cases:
            fees = sim.calculate_fees(qty, prc)
            expected = qty * prc * (self.config_with_costs.taker_fee_bps / 10000)
            self.assertAlmostEqual(fees, expected, places=2)
    
    def test_volatility_based_slippage_scaling(self):
        """Test that slippage scales with volatility (ATR)."""
        sim = BacktestExecutionSimulator(self.config_with_costs)
        
        price = 50000.0
        low_atr = 100.0   # Low volatility
        high_atr = 2000.0 # High volatility
        
        # Test multiple times to account for randomness
        low_vol_slippages = []
        high_vol_slippages = []
        
        for _ in range(10):
            np.random.seed(_)  # Different seed each time
            low_vol_price = sim.apply_slippage(price, 'BUY', low_atr)
            low_vol_slippages.append(abs(low_vol_price - price))
            
            np.random.seed(_)  # Same seed for fair comparison
            high_vol_price = sim.apply_slippage(price, 'BUY', high_atr)
            high_vol_slippages.append(abs(high_vol_price - price))
        
        # Average slippage should be higher with high volatility
        avg_low_vol_slip = np.mean(low_vol_slippages)
        avg_high_vol_slip = np.mean(high_vol_slippages)
        
        self.assertGreater(avg_high_vol_slip, avg_low_vol_slip)
    
    @patch('backtesting.backtest.fetch_historical')
    def test_pnl_degradation_with_costs(self, mock_fetch):
        """Test PnL degradation when execution costs are applied."""
        # Mock data fetch
        mock_fetch.return_value = self.test_data_15m
        
        # Create strategies with and without costs
        strategy_no_costs = MultiTimeframeStrategy(self.config_no_costs)
        strategy_with_costs = MultiTimeframeStrategy(self.config_with_costs)
        
        # Run backtests
        engine_no_costs = BacktestEngine(strategy_no_costs, self.config_no_costs)
        engine_with_costs = BacktestEngine(strategy_with_costs, self.config_with_costs)
        
        # Mock the data preparation to return profitable signals
        with patch.object(strategy_no_costs, 'prepare_data') as mock_prep_no_costs, \
             patch.object(strategy_with_costs, 'prepare_data') as mock_prep_with_costs:
            
            # Create data that will generate profitable signals
            mock_data = self.test_data_15m.copy()
            mock_data['ema20'] = mock_data['close'] + 100  # EMA20 > close (bullish)
            mock_data['ema50'] = mock_data['close'] - 100  # EMA50 < close (bullish)
            mock_data['atr'] = 1000.0
            mock_data['rsi_1h'] = 60.0  # RSI > 50 (bullish)
            
            mock_prep_no_costs.return_value = mock_data
            mock_prep_with_costs.return_value = mock_data.copy()
            
            # Run backtests
            results_no_costs = engine_no_costs.run_backtest('2023-01-01', '2023-01-02')
            results_with_costs = engine_with_costs.run_backtest('2023-01-01', '2023-01-02')
            
            # Performance should be worse with costs
            if results_no_costs['trades'] > 0 and results_with_costs['trades'] > 0:
                self.assertLess(
                    results_with_costs['final_equity'], 
                    results_no_costs['final_equity']
                )
                
                # Should have recorded execution costs
                self.assertGreater(results_with_costs.get('total_fees', 0), 0)
                self.assertGreater(results_with_costs.get('total_slippage_cost', 0), 0)
    
    def test_execution_cost_percentage_impact(self):
        """Test that execution costs represent expected percentage of trades."""
        sim = BacktestExecutionSimulator(self.config_with_costs)
        
        # Simulate a round trip (buy + sell)
        entry_price = 50000.0
        exit_price = 52000.0
        quantity = 1.0
        atr = 1000.0
        
        # Entry costs
        entry_slipped = sim.apply_slippage(entry_price, 'BUY', atr)
        entry_fees = sim.calculate_fees(quantity, entry_slipped)
        entry_slippage_cost = abs(entry_slipped - entry_price) * quantity
        
        # Exit costs
        exit_slipped = sim.apply_slippage(exit_price, 'SELL', atr)
        exit_fees = sim.calculate_fees(quantity, exit_slipped)
        exit_slippage_cost = abs(exit_slipped - exit_price) * quantity
        
        # Total costs
        total_fees = entry_fees + exit_fees
        total_slippage = entry_slippage_cost + exit_slippage_cost
        total_costs = total_fees + total_slippage
        
        # Trade value
        trade_value = quantity * entry_price
        
        # Cost as percentage of trade value
        cost_percentage = (total_costs / trade_value) * 100
        
        # Should be reasonable (fees alone should be ~0.2% for round trip)
        self.assertGreater(cost_percentage, 0.1)  # At least 0.1%
        self.assertLess(cost_percentage, 2.0)     # Less than 2%
    
    def test_cost_impact_on_small_vs_large_trades(self):
        """Test that costs have different relative impact on small vs large trades."""
        sim = BacktestExecutionSimulator(self.config_with_costs)
        
        price = 50000.0
        atr = 1000.0
        
        # Small trade
        small_qty = 0.001
        small_fees = sim.calculate_fees(small_qty, price)
        small_trade_value = small_qty * price
        small_cost_pct = (small_fees / small_trade_value) * 100
        
        # Large trade
        large_qty = 10.0
        large_fees = sim.calculate_fees(large_qty, price)
        large_trade_value = large_qty * price
        large_cost_pct = (large_fees / large_trade_value) * 100
        
        # Fee percentage should be the same (linear scaling)
        self.assertAlmostEqual(small_cost_pct, large_cost_pct, places=6)
        
        # But absolute costs should be different
        self.assertGreater(large_fees, small_fees)
    
    def test_cumulative_cost_impact(self):
        """Test cumulative impact of costs over multiple trades."""
        sim = BacktestExecutionSimulator(self.config_with_costs)
        
        # Simulate 10 round-trip trades
        num_trades = 10
        total_fees = 0
        total_slippage = 0
        
        for i in range(num_trades):
            entry_price = 50000 + i * 100  # Varying prices
            exit_price = entry_price + 500  # Profitable trades
            quantity = 1.0
            atr = 1000.0
            
            # Entry
            entry_slipped = sim.apply_slippage(entry_price, 'BUY', atr)
            entry_fees = sim.calculate_fees(quantity, entry_slipped)
            entry_slippage_cost = abs(entry_slipped - entry_price) * quantity
            
            # Exit
            exit_slipped = sim.apply_slippage(exit_price, 'SELL', atr)
            exit_fees = sim.calculate_fees(quantity, exit_slipped)
            exit_slippage_cost = abs(exit_slipped - exit_price) * quantity
            
            total_fees += entry_fees + exit_fees
            total_slippage += entry_slippage_cost + exit_slippage_cost
        
        # Total costs should be significant
        total_costs = total_fees + total_slippage
        self.assertGreater(total_costs, 0)
        
        # Fees should be predictable (20 bps per round trip * 10 trades * ~50k per trade)
        expected_fees_approx = 10 * 2 * (10 / 10000) * 50000  # ~1000
        self.assertAlmostEqual(total_fees, expected_fees_approx, delta=200)

if __name__ == '__main__':
    unittest.main()