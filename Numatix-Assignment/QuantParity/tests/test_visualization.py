"""
Test suite for visualization validation - chart generation without crashes.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
import tempfile
import os
import sys

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from visualization.charts import ChartGenerator
from backtesting.analyzer import Analyzer

class TestVisualizationValidation(unittest.TestCase):
    """Test visualization generation without crashes."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create sample trade data
        dates = pd.date_range('2023-01-01', periods=50, freq='1H')
        np.random.seed(42)
        
        # Generate realistic trade data
        pnl_values = np.random.normal(10, 50, 50)  # Mean profit with variance
        cumulative_pnl = np.cumsum(pnl_values)
        
        self.sample_trades = pd.DataFrame({
            'timestamp': dates,
            'direction': np.random.choice(['LONG', 'SHORT'], 50),
            'position_size': np.random.uniform(0.1, 2.0, 50),
            'entry_price': np.random.uniform(45000, 55000, 50),
            'exit_price': np.random.uniform(45000, 55000, 50),
            'pnl': pnl_values,
            'gross_pnl': pnl_values + np.random.uniform(5, 15, 50),  # Add fees
            'fees': np.random.uniform(5, 15, 50),
            'slippage_bps': np.random.uniform(2, 8, 50),
            'holding_time': np.random.uniform(0.5, 4.0, 50),
            'metadata': [f'equity={10000 + cp:.2f}' for cp in cumulative_pnl]
        })
        
        # Create temporary CSV file
        self.temp_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        self.sample_trades.to_csv(self.temp_csv.name, index=False)
        self.temp_csv.close()
        
        self.chart_generator = ChartGenerator()
    
    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.temp_csv.name):
            os.unlink(self.temp_csv.name)
    
    @patch('matplotlib.pyplot.show')
    def test_equity_curve_generation(self, mock_show):
        """Test equity curve generation without crashes."""
        try:
            self.chart_generator.plot_equity_curve(self.temp_csv.name, show_drawdown=True)
            self.chart_generator.plot_equity_curve(self.temp_csv.name, show_drawdown=False)
            mock_show.assert_called()
        except Exception as e:
            self.fail(f"Equity curve generation failed: {e}")
    
    @patch('matplotlib.pyplot.show')
    def test_drawdown_analysis_generation(self, mock_show):
        """Test drawdown analysis generation without crashes."""
        try:
            self.chart_generator.plot_drawdown_analysis(self.temp_csv.name)
            mock_show.assert_called()
        except Exception as e:
            self.fail(f"Drawdown analysis generation failed: {e}")
    
    @patch('matplotlib.pyplot.show')
    def test_pnl_scatter_generation(self, mock_show):
        """Test PnL scatter plot generation without crashes."""
        try:
            self.chart_generator.plot_pnl_scatter(self.temp_csv.name)
            mock_show.assert_called()
        except Exception as e:
            self.fail(f"PnL scatter generation failed: {e}")
    
    @patch('matplotlib.pyplot.show')
    def test_rolling_metrics_generation(self, mock_show):
        """Test rolling metrics generation without crashes."""
        try:
            self.chart_generator.plot_rolling_metrics(self.temp_csv.name, window=10)
            mock_show.assert_called()
        except Exception as e:
            self.fail(f"Rolling metrics generation failed: {e}")
    
    @patch('matplotlib.pyplot.show')
    def test_multi_symbol_comparison(self, mock_show):
        """Test multi-symbol comparison chart generation."""
        # Create mock multi-symbol results
        mock_results = {
            'results': {
                'BTCUSDT': {'total_return': 0.15, 'trades': 25},
                'ETHUSDT': {'total_return': 0.08, 'trades': 30},
                'BNBUSDT': {'total_return': 0.12, 'trades': 20}
            }
        }
        
        try:
            self.chart_generator.plot_multi_symbol_comparison(mock_results)
            mock_show.assert_called()
        except Exception as e:
            self.fail(f"Multi-symbol comparison generation failed: {e}")
    
    def test_empty_data_handling(self):
        """Test handling of empty data without crashes."""
        # Create empty CSV
        empty_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        pd.DataFrame().to_csv(empty_csv.name, index=False)
        empty_csv.close()
        
        try:
            # These should handle empty data gracefully
            with patch('matplotlib.pyplot.show'):
                self.chart_generator.plot_equity_curve(empty_csv.name)
                self.chart_generator.plot_drawdown_analysis(empty_csv.name)
                self.chart_generator.plot_pnl_scatter(empty_csv.name)
                self.chart_generator.plot_rolling_metrics(empty_csv.name)
        except Exception as e:
            self.fail(f"Empty data handling failed: {e}")
        finally:
            os.unlink(empty_csv.name)
    
    def test_missing_file_handling(self):
        """Test handling of missing files without crashes."""
        non_existent_file = 'non_existent_file.csv'
        
        # Should handle missing files gracefully (log error but not crash)
        try:
            with patch('matplotlib.pyplot.show'):
                self.chart_generator.plot_equity_curve(non_existent_file)
                self.chart_generator.plot_drawdown_analysis(non_existent_file)
                self.chart_generator.plot_pnl_scatter(non_existent_file)
                self.chart_generator.plot_rolling_metrics(non_existent_file)
        except FileNotFoundError:
            pass  # Expected behavior
        except Exception as e:
            self.fail(f"Unexpected error handling missing file: {e}")
    
    def test_insufficient_data_for_rolling_metrics(self):
        """Test rolling metrics with insufficient data."""
        # Create CSV with only 5 trades
        small_data = self.sample_trades.head(5)
        small_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        small_data.to_csv(small_csv.name, index=False)
        small_csv.close()
        
        try:
            with patch('matplotlib.pyplot.show'):
                # Should handle gracefully when window > data length
                self.chart_generator.plot_rolling_metrics(small_csv.name, window=10)
        except Exception as e:
            self.fail(f"Insufficient data handling failed: {e}")
        finally:
            os.unlink(small_csv.name)
    
    def test_analyzer_visualization_hooks(self):
        """Test analyzer visualization hooks work correctly."""
        analyzer = Analyzer()
        
        try:
            # Test analyze_trades
            metrics = analyzer.analyze_trades(self.temp_csv.name)
            self.assertIsInstance(metrics, dict)
            self.assertIn('total_trades', metrics)
            
            # Test rolling metrics
            rolling_metrics = analyzer.get_rolling_metrics()
            self.assertIsInstance(rolling_metrics, dict)
            
            # Test execution cost breakdown
            cost_breakdown = analyzer.get_execution_cost_breakdown()
            self.assertIsInstance(cost_breakdown, dict)
            
            # Test benchmark comparison
            benchmark_comparison = analyzer.calculate_benchmark_comparison()
            self.assertIsInstance(benchmark_comparison, dict)
            
        except Exception as e:
            self.fail(f"Analyzer visualization hooks failed: {e}")
    
    def test_chart_data_validation(self):
        """Test that charts validate data before plotting."""
        # Create data with missing required columns
        incomplete_data = pd.DataFrame({
            'timestamp': pd.date_range('2023-01-01', periods=10),
            'pnl': np.random.normal(0, 10, 10)
            # Missing other required columns
        })
        
        incomplete_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        incomplete_data.to_csv(incomplete_csv.name, index=False)
        incomplete_csv.close()
        
        try:
            with patch('matplotlib.pyplot.show'):
                # Should handle missing columns gracefully
                self.chart_generator.plot_equity_curve(incomplete_csv.name)
        except KeyError:
            pass  # Expected if required columns are missing
        except Exception as e:
            self.fail(f"Data validation failed unexpectedly: {e}")
        finally:
            os.unlink(incomplete_csv.name)
    
    def test_recovery_periods_calculation(self):
        """Test recovery periods calculation doesn't crash."""
        try:
            # This tests the private method indirectly
            with patch('matplotlib.pyplot.show'):
                self.chart_generator.plot_drawdown_analysis(self.temp_csv.name)
        except Exception as e:
            self.fail(f"Recovery periods calculation failed: {e}")
    
    @patch('matplotlib.pyplot.show')
    def test_chart_styling_consistency(self, mock_show):
        """Test that charts maintain consistent styling."""
        try:
            # Generate multiple charts to test styling consistency
            self.chart_generator.plot_equity_curve(self.temp_csv.name)
            self.chart_generator.plot_pnl_scatter(self.temp_csv.name)
            self.chart_generator.plot_rolling_metrics(self.temp_csv.name)
            
            # Should complete without styling errors
            self.assertTrue(mock_show.called)
        except Exception as e:
            self.fail(f"Chart styling consistency failed: {e}")

if __name__ == '__main__':
    unittest.main()