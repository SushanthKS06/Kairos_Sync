# Multi-Timeframe Trading Strategy

A production-ready Python trading system implementing multi-timeframe strategy with strict backtest/live parity using Binance data.

## Overview

This system generates entry signals on 15-minute candles, confirms them using 1-hour candles, and maintains identical strategy logic for both backtesting and live trading. All OHLCV data is fetched from Binance API to ensure complete parity.

## Features

- **Multi-timeframe Strategy**: 15m entry signals with 1h confirmations
- **Backtest/Live Parity**: Identical strategy logic for both modes
- **Advanced Risk Management**: Dynamic trailing stops, drawdown limits, position caps
- **Execution Reliability**: Order normalization, retry logic, network resilience
- **Robustness Testing**: Walk-forward validation, Monte Carlo, multi-symbol testing
- **Performance Visualization**: Equity curves, drawdown charts, rolling metrics
- **Comprehensive Logging**: All trades logged to CSV with uniform structure
- **Binance Integration**: Historical and live data from Binance API

## Strategy Logic

### Signal Generation
- **15m Timeframe**: EMA20, EMA50, ATR indicators
- **1h Timeframe**: RSI14 confirmation
- **Long Signal**: EMA20 > EMA50 AND RSI > 50
- **Short Signal**: EMA20 < EMA50 AND RSI < 50
- **Hold**: All other conditions

### Risk Management
- **Position Size**: `(risk_fraction * equity) / ATR`
- **Stop Loss**: `entry_price ± ATR * atr_multiplier_sl`
- **Take Profit**: `entry_price ± ATR * atr_multiplier_tp`

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Environment Configuration
Create `.env` file in project root:
```env
BINANCE_API_KEY=your_testnet_api_key
BINANCE_SECRET_KEY=your_testnet_secret_key
BINANCE_BASE_URL=https://testnet.binance.vision
SYMBOL=BTCUSDT
RISK_FRACTION=0.02
ATR_MULTIPLIER_SL=2.0
ATR_MULTIPLIER_TP=3.0
MAX_DAILY_DD_PERCENT=0.05
MAX_CONSECUTIVE_LOSSES=3
TRAILING_ATR_MULTIPLIER=1.5
MAX_ORDER_RETRIES=3
NETWORK_RETRY_BACKOFF_SECONDS=5
MIN_NOTIONAL_USD=10
```

### 3. Directory Structure
```
├── config/config.py
├── src/
│   ├── strategy/
│   ├── backtesting/
│   ├── trading/
│   └── utils/
└── data/
```

## Usage

### Running Backtests
```python
from src.backtesting.backtest import BacktestEngine
from src.strategy.multi_tf import MultiTimeframeStrategy
from config.config import Config

# Initialize
config = Config()
strategy = MultiTimeframeStrategy(config)
engine = BacktestEngine(strategy, config)

# Run backtest
results = engine.run_backtest(
    start_date='2023-01-01',
    end_date='2023-12-31'
)
```

### Analyzing Results
```python
from src.backtesting.analyzer import Analyzer

analyzer = Analyzer()
metrics = analyzer.analyze_trades('data/backtest_trades.csv')
analyzer.plot_equity_curve()
```

### Live Trading
```python
from src.trading.executor import LiveExecutionEngine
from src.strategy.multi_tf import MultiTimeframeStrategy
from config.config import Config

# Initialize
config = Config()
strategy = MultiTimeframeStrategy(config)
executor = LiveExecutionEngine(strategy, config)

# Start live trading
executor.run()
```

## Trade Logging Format

Both backtest and live trades are logged with identical structure:
```csv
timestamp,direction,position_size,entry_price,exit_price,pnl,holding_time,metadata
```

## Performance Metrics

The analyzer provides:
- **Sharpe Ratio**: Risk-adjusted returns
- **Maximum Drawdown**: Largest peak-to-trough decline
- **Compound Return**: Total return over period
- **Win Rate**: Percentage of profitable trades
- **Exposure**: Time in market percentage
- **Average Holding Time**: Mean trade duration

## API Usage Examples

### Fetch Historical Data
```python
from src.utils.data import fetch_historical

df = fetch_historical('BTCUSDT', '15m', '2023-01-01', '2023-12-31')
```

### Multi-timeframe Synchronization
```python
from src.utils.data import synchronize_multi_tf

df_15m = fetch_historical('BTCUSDT', '15m', '2023-01-01', '2023-12-31')
df_1h = fetch_historical('BTCUSDT', '1h', '2023-01-01', '2023-12-31')
aligned_data = synchronize_multi_tf(df_15m, df_1h)
```

## Architecture

### Strategy Layer
- `StrategyBase`: Abstract interface defining required methods
- `MultiTimeframeStrategy`: Concrete implementation with TA indicators

### Backtesting Layer
- `BacktestEngine`: Executes strategy on historical data
- `Analyzer`: Computes performance metrics and visualizations

### Trading Layer
- `Exchange`: Binance API wrapper for data and orders
- `LiveExecutionEngine`: Real-time trading loop

### Utilities
- `Logger`: Timestamped logging utilities
- `Data`: Unified OHLCV data handling

## Development Guidelines

1. **Parity Enforcement**: Strategy logic must be identical between backtest and live
2. **No Direct Exchange Access**: Strategy classes must not access exchange layer
3. **Comprehensive Logging**: All operations must be logged with timestamps
4. **Error Handling**: Robust exception handling for API failures
5. **Configuration Management**: All parameters externalized to config

## Testing

Always test on Binance Testnet before live deployment:
1. Verify API connectivity
2. Test order placement and cancellation
3. Validate data synchronization
4. Confirm strategy signal generation
5. Check trade logging accuracy

## Security

- Never commit API keys to version control
- Use environment variables for sensitive data
- Implement proper error handling for API failures
- Monitor for unusual trading patterns

## Troubleshooting

### Common Issues
1. **API Rate Limits**: Implement proper delays between requests
2. **Data Synchronization**: Ensure timestamps align across timeframes
3. **Order Execution**: Handle partial fills and rejections
4. **Network Issues**: Implement retry logic for API calls

### Logging
Check logs in:
- Console output for real-time monitoring
- CSV files for trade history
- Error logs for debugging

## Contributing

1. Follow existing code structure
2. Add comprehensive docstrings
3. Include unit tests for new features
4. Maintain backtest/live parity
5. Update documentation

## License

This project is for educational and testing purposes. Use at your own risk in live trading environments.