import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import unittest
import pandas as pd
import tempfile
from src.matching.trade_matcher import TradeMatcher
from src.utils.csv_writer import CSVWriter

class TestTradeMatching(unittest.TestCase):
    """Test trade matching functionality"""
    
    def setUp(self):
        self.matcher = TradeMatcher()
        
    def test_trade_file_loading(self):
        """Test loading trades from CSV files"""
        # Create temporary CSV file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write('trade_id,timestamp,symbol,action,quantity,price,reason,status\n')
            f.write('1,2024-01-01 10:00:00,BTCUSDT,BUY,0.001,50000.0,Long crossover,FILLED\n')
            f.write('2,2024-01-01 11:00:00,BTCUSDT,CLOSE,0.001,50100.0,Exit signal,FILLED\n')
            temp_file = f.name
            
        try:
            trades = self.matcher._load_trades(temp_file, "TEST")
            self.assertIsNotNone(trades)
            self.assertEqual(len(trades), 2)
            self.assertEqual(trades.iloc[0]['action'], 'BUY')
            self.assertEqual(trades.iloc[1]['action'], 'CLOSE')
        finally:
            os.unlink(temp_file)
            
    def test_trade_count_comparison(self):
        """Test trade count comparison logic"""
        # Create sample dataframes
        bt_trades = pd.DataFrame({
            'action': ['BUY', 'CLOSE', 'SELL', 'CLOSE'],
            'timestamp': pd.date_range('2024-01-01', periods=4, freq='1H')
        })
        
        live_trades = pd.DataFrame({
            'action': ['BUY', 'CLOSE', 'SELL', 'CLOSE'],
            'timestamp': pd.date_range('2024-01-01', periods=4, freq='1H')
        })
        
        # This should pass (identical counts)
        self.matcher._compare_trade_counts(bt_trades, live_trades)
        
    def test_direction_comparison(self):
        """Test trade direction comparison"""
        bt_trades = pd.DataFrame({
            'action': ['BUY', 'CLOSE', 'SELL', 'CLOSE', 'BUY', 'CLOSE']
        })
        
        live_trades = pd.DataFrame({
            'action': ['BUY', 'CLOSE', 'SELL', 'CLOSE', 'BUY', 'CLOSE']
        })
        
        # This should show matching directions
        self.matcher._compare_trade_directions(bt_trades, live_trades)
        
if __name__ == '__main__':
    unittest.main()