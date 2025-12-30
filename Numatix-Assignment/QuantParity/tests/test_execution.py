"""
Test suite for execution validation - order normalization, retries, execution realism.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
from datetime import datetime
import sys
import os

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from trading.exchange import BinanceExchange, ExecutionSimulator, ExchangeFactory
from config.config import Config

class TestExecutionValidation(unittest.TestCase):
    """Test execution validation and realism."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Mock config
        self.config = Mock()
        self.config.api_key = 'test_key'
        self.config.api_secret = 'test_secret'
        self.config.slippage_bps = 5.0
        self.config.maker_fee_bps = 10.0
        self.config.taker_fee_bps = 10.0
        self.config.volatility_slippage_multiplier = 2.0
        self.config.latency_ms = 100
        self.config.max_order_retries = 3
        self.config.network_retry_backoff_seconds = 1
        self.config.min_notional_usd = 10.0
        self.config.dry_run_mode = True
        self.config.exchange_name = 'binance'
        
        # Create sample symbol info
        self.sample_symbol_info = {
            'BTCUSDT': {
                'tick_size': 0.01,
                'step_size': 0.001,
                'min_notional': 10.0
            }
        }
    
    def test_order_quantity_normalization(self):
        """Test quantity normalization to exchange step size."""
        with patch('trading.exchange.Client'):
            exchange = BinanceExchange(self.config)
            exchange.symbol_info = self.sample_symbol_info
            
            # Test quantity normalization
            normalized = exchange._normalize_quantity('BTCUSDT', 1.2345)
            expected = round(1.2345 / 0.001) * 0.001
            self.assertAlmostEqual(normalized, expected, places=6)
    
    def test_order_price_normalization(self):
        """Test price normalization to exchange tick size."""
        with patch('trading.exchange.Client'):
            exchange = BinanceExchange(self.config)
            exchange.symbol_info = self.sample_symbol_info
            
            # Test price normalization
            normalized = exchange._normalize_price('BTCUSDT', 50000.123)
            expected = round(50000.123 / 0.01) * 0.01
            self.assertAlmostEqual(normalized, expected, places=2)
    
    def test_minimum_notional_check(self):
        """Test minimum notional validation."""
        with patch('trading.exchange.Client'):
            exchange = BinanceExchange(self.config)
            exchange.symbol_info = self.sample_symbol_info
            
            # Test above minimum
            self.assertTrue(exchange._check_min_notional('BTCUSDT', 0.001, 50000))
            
            # Test below minimum
            self.assertFalse(exchange._check_min_notional('BTCUSDT', 0.0001, 50000))
    
    def test_slippage_calculation(self):
        """Test slippage calculation with and without volatility."""
        simulator = ExecutionSimulator(self.config)
        
        base_price = 50000.0
        
        # Test buy order slippage (should increase price)
        slipped_price = simulator.apply_slippage(base_price, 'BUY')
        self.assertGreater(slipped_price, base_price)
        
        # Test sell order slippage (should decrease price)
        slipped_price = simulator.apply_slippage(base_price, 'SELL')
        self.assertLess(slipped_price, base_price)
        
        # Test with ATR (should increase slippage)
        atr = 1000.0  # High volatility
        slipped_price_with_atr = simulator.apply_slippage(base_price, 'BUY', atr)
        slipped_price_without_atr = simulator.apply_slippage(base_price, 'BUY')
        
        # With ATR should have more slippage on average
        self.assertNotEqual(slipped_price_with_atr, slipped_price_without_atr)
    
    def test_fee_calculation(self):
        """Test trading fee calculation."""
        simulator = ExecutionSimulator(self.config)
        
        quantity = 1.0
        price = 50000.0
        
        # Test taker fees
        fees = simulator.apply_fees(quantity, price, is_maker=False)
        expected_fees = quantity * price * (self.config.taker_fee_bps / 10000)
        self.assertAlmostEqual(fees, expected_fees, places=2)
        
        # Test maker fees
        fees = simulator.apply_fees(quantity, price, is_maker=True)
        expected_fees = quantity * price * (self.config.maker_fee_bps / 10000)
        self.assertAlmostEqual(fees, expected_fees, places=2)
    
    @patch('trading.exchange.time.sleep')
    def test_latency_simulation(self, mock_sleep):
        """Test execution latency simulation."""
        simulator = ExecutionSimulator(self.config)
        
        simulator.simulate_latency()
        
        # Should call sleep with some positive value
        mock_sleep.assert_called_once()
        call_args = mock_sleep.call_args[0][0]
        self.assertGreater(call_args, 0)
    
    @patch('trading.exchange.Client')
    def test_dry_run_mode(self, mock_client):
        """Test dry run mode order simulation."""
        exchange = BinanceExchange(self.config)
        exchange.symbol_info = self.sample_symbol_info
        
        # Mock ticker response
        mock_client.return_value.get_symbol_ticker.return_value = {'price': '50000.0'}
        
        # Place order in dry run mode
        result = exchange.place_order('BTCUSDT', 'BUY', 0.001, 50000.0, 100.0)
        
        # Should return simulated order
        self.assertTrue(result.get('dry_run', False))
        self.assertEqual(result['symbol'], 'BTCUSDT')
        self.assertEqual(result['side'], 'BUY')
        self.assertIn('fees', result)
    
    @patch('trading.exchange.Client')
    def test_order_retry_logic(self, mock_client):
        """Test order retry with exponential backoff."""
        self.config.dry_run_mode = False
        exchange = BinanceExchange(self.config)
        exchange.symbol_info = self.sample_symbol_info
        
        # Mock client to raise exception first two times, succeed third time
        mock_client.return_value.get_symbol_ticker.return_value = {'price': '50000.0'}
        mock_client.return_value.order_market.side_effect = [
            Exception("Network error"),
            Exception("Network error"),
            {'orderId': 123, 'status': 'FILLED'}
        ]
        
        with patch('trading.exchange.time.sleep') as mock_sleep:
            result = exchange.place_order('BTCUSDT', 'BUY', 0.001, 50000.0)
            
            # Should succeed on third attempt
            self.assertEqual(result['orderId'], 123)
            
            # Should have called sleep twice (for first two failures)
            self.assertEqual(mock_sleep.call_count, 2)
    
    def test_exchange_factory(self):
        """Test exchange factory creation."""
        # Test Binance creation
        exchange = ExchangeFactory.create_exchange(self.config)
        self.assertIsInstance(exchange, BinanceExchange)
        
        # Test unsupported exchange
        self.config.exchange_name = 'unsupported'
        with self.assertRaises(ValueError):
            ExchangeFactory.create_exchange(self.config)
        
        # Test not implemented exchanges
        self.config.exchange_name = 'bybit'
        with self.assertRaises(NotImplementedError):
            ExchangeFactory.create_exchange(self.config)

if __name__ == '__main__':
    unittest.main()