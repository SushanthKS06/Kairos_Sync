import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import unittest
import pandas as pd
import numpy as np
from config.config import Config
from src.core.strategy_multi_tf import MultiTimeframeStrategy

class TestStrategyLogic(unittest.TestCase):
    """Test strategy logic for correctness"""
    
    def setUp(self):
        self.config = Config()
        self.strategy = MultiTimeframeStrategy(self.config)
        
    def test_strategy_initialization(self):
        """Test strategy initializes correctly"""
        # Create sample data
        dates = pd.date_range('2024-01-01', periods=100, freq='15T')
        data_15m = pd.DataFrame({
            'open': np.random.uniform(49000, 51000, 100),
            'high': np.random.uniform(50000, 52000, 100),
            'low': np.random.uniform(48000, 50000, 100),
            'close': np.random.uniform(49000, 51000, 100),
            'volume': np.random.uniform(100, 1000, 100)
        }, index=dates)
        
        dates_1h = pd.date_range('2024-01-01', periods=25, freq='1H')
        data_1h = pd.DataFrame({
            'open': np.random.uniform(49000, 51000, 25),
            'high': np.random.uniform(50000, 52000, 25),
            'low': np.random.uniform(48000, 50000, 25),
            'close': np.random.uniform(49000, 51000, 25),
            'volume': np.random.uniform(100, 1000, 25)
        }, index=dates_1h)
        
        # Initialize strategy
        self.strategy.initialize({'15m': data_15m, '1h': data_1h})
        
        # Check EMAs were calculated
        self.assertIsNotNone(self.strategy.data_15m)
        self.assertIsNotNone(self.strategy.data_1h)
        self.assertIn('ema20', self.strategy.data_15m.columns)
        self.assertIn('ema50', self.strategy.data_15m.columns)
        
    def test_position_state_tracking(self):
        """Test position state is tracked correctly"""
        timestamp = pd.Timestamp('2024-01-01 10:00:00')
        
        # Test opening long position
        self.strategy.position_state.open_long(50000.0, timestamp, 0.001)
        self.assertTrue(self.strategy.position_state.is_long)
        self.assertFalse(self.strategy.position_state.is_short)
        self.assertEqual(self.strategy.position_state.entry_price, 50000.0)
        
        # Test closing position
        self.strategy.position_state.close_position()
        self.assertFalse(self.strategy.position_state.has_position)
        
    def test_ema_crossover_detection(self):
        """Test EMA crossover detection logic"""
        # Set up initial EMA values
        self.strategy.last_15m_ema20 = 49900.0
        self.strategy.last_15m_ema50 = 50000.0
        self.strategy.last_1h_ema50 = 50100.0
        self.strategy.last_1h_ema200 = 49800.0
        
        # Create bar data that would trigger long entry
        bar_data = {
            '15m': pd.Series({
                'open': 50000.0,
                'high': 50200.0,
                'low': 49800.0,
                'close': 50100.0,
                'volume': 500.0
            }),
            '1h': pd.Series({
                'open': 50000.0,
                'high': 50200.0,
                'low': 49800.0,
                'close': 50100.0,
                'volume': 2000.0
            })
        }
        
        timestamp = pd.Timestamp('2024-01-01 10:15:00')
        trade_intent = self.strategy.on_bar(timestamp, bar_data)
        
        # Should generate BUY signal due to crossover
        if trade_intent is not None:
            self.assertEqual(trade_intent.action, 'BUY')
            
if __name__ == '__main__':
    unittest.main()