# Multi-Timeframe Trading Strategy - Production Ready

A sophisticated, production-ready Python trading system implementing multi-timeframe strategy with comprehensive risk management, execution realism, and advanced validation capabilities.

## 🎯 Overview

This system generates entry signals on 15-minute candles, confirms them using 1-hour candles, and maintains **strict backtest/live parity** with identical strategy logic. All OHLCV data is fetched from Binance API with comprehensive execution cost modeling including slippage, fees, and latency simulation.

## ✨ Key Features

### 🧠 **Core Strategy**
- **Multi-timeframe Strategy**: 15m entry signals with 1h confirmations
- **Backtest/Live Parity**: Identical strategy logic guaranteed
- **Technical Indicators**: EMA20/50, ATR14, RSI14 with TA library
- **Signal Logic**: EMA crossover + RSI confirmation

### 💎 **Trade Quality & Cost Efficiency**
- **EXPOSURE Throttling**: Limits trade frequency based on a rolling window of recent signals to reduce over-trading.
- **REGIME Filtering**: Trades only during strong trends, identified by ADX and Bollinger Band Width expansion on a higher timeframe.
- **STACK Alpha Filters**: Confirms trades by requiring a minimum number of secondary alpha filters (CCI, VWAP deviation) to be met.
- **LIMITMAKER Passive Execution**: Reduces trading costs by placing passive limit orders at the bid/ask edge instead of market orders.
- **TIMEFILTER**: Restricts new entries to specific UTC trading hours to avoid illiquid periods.
- **SLIPPAGECUT**: Rejects trades if the estimated slippage (from ATR and spread) is too high, preventing execution in high-friction environments.

### 🛡️ **Advanced Risk Management**
- **Dynamic Trailing Stops**: ATR-based stops that tighten as trades move favorably
- **Drawdown Kill Switch**: Automatic trading halt at configurable drawdown threshold
- **Exposure Throttling**: Maximum time-in-market percentage limits
- **Consecutive Loss Protection**: Position size reduction after multiple losses
- **Equity Cap Sizing**: Maximum position value as percentage of equity
- **Cooldown Periods**: Trading pause after large losses

### ⚡ **Execution Realism**
- **Slippage Modeling**: Basis points + volatility-based slippage
- **Trading Fees**: Configurable maker/taker fee simulation
- **Latency Simulation**: Network delay modeling with jitter
- **Order Normalization**: Tick size, step size, minimum notional compliance
- **Retry Logic**: Exponential backoff for failed orders
- **Dry Run Mode**: Safe testing without actual execution

### 🔬 **Validation & Testing**
- **Comprehensive Test Suite**: 50+ unit tests covering all components
- **Parity Validation**: Ensures identical backtest/live signals
- **Execution Cost Testing**: Validates slippage and fee impact
- **Risk Management Testing**: Verifies all safety mechanisms
- **Visualization Testing**: Chart generation without crashes

### 📊 **Advanced Analytics**
- **Enhanced Metrics**: Sharpe, Sortino, Calmar ratios with execution costs
- **Rolling Analysis**: Time-series performance metrics
- **Benchmark Comparison**: Strategy vs buy-and-hold analysis
- **Execution Cost Breakdown**: Detailed fee and slippage analysis

### 🎨 **Professional Visualizations**
- **Equity Curves**: With volatility overlays and drawdown analysis
- **Drawdown Heatmaps**: Time-based risk pattern identification
- **Parameter Optimization**: Sensitivity analysis heatmaps
- **Multi-Symbol Comparison**: Violin plots and performance matrices
- **Stress Test Overlays**: Scenario analysis visualization

### ⚡ **Stress Testing**
- **Macro Regime Testing**: Low/normal/high/crisis volatility scenarios
- **Volume Shock Simulation**: Liquidity crisis modeling
- **Price Gap Injection**: Weekend gaps and FOMC-style events
- **Comprehensive Scoring**: Overall resilience grading (A-F)

### 🏢 **Exchange Abstraction**
- **Multi-Venue Support**: Binance (implemented), Bybit/Coinbase (ready)
- **Exchange Factory**: Pluggable exchange architecture
- **Unified Interface**: Consistent API across exchanges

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

## Trade Flow with Filters

The system now employs a multi-stage filtering pipeline to enhance trade quality before execution. A signal must pass all active filters to be sent to the execution engine.

1.  **Base Signal Generation**: The core multi-timeframe logic (EMA crossover + RSI) generates a `LONG`, `SHORT`, or `HOLD` signal.
2.  **Time Filter**: Rejects `LONG`/`SHORT` signals if they occur outside of the `ALLOWED_TRADING_START_HOUR` and `ALLOWED_TRADING_END_HOUR`.
3.  **Exposure Filter**: Rejects signals if the density of recent trades exceeds `MAX_EXPOSURE_PERCENT`.
4.  **Regime Filter**: Rejects signals if the market is not in a strong trend (ADX > `REGIME_ADX_THRESHOLD` and Bollinger Band Width is expanding).
5.  **Stack Filter**: Rejects signals if the number of confirming secondary alphas (CCI, VWAP) is less than `STACK_FILTERS_REQUIRED`.
6.  **Slippage Cut Filter**: *Before execution*, the trade is simulated. If the estimated slippage is greater than `SLIPPAGE_CUT_THRESHOLD_BPS`, the trade is aborted.
7.  **Execution**: If all filters pass, the order is sent for execution, using either a passive limit order (`MAKER_ONLY_MODE=True`) or a market order.

This pipeline significantly reduces the number of executed trades, focusing only on high-conviction signals in favorable market conditions, while also managing execution costs. This typically leads to a lower trade count but aims for a higher win rate and improved net PnL after costs.

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

## 📊 Configuration Parameters

### Core Trading
```env
SYMBOL=BTCUSDT                    # Trading pair
RISK_FRACTION=0.02                # 2% of equity per trade
ATR_MULTIPLIER_SL=2.0             # Stop loss distance
ATR_MULTIPLIER_TP=3.0             # Take profit distance
```

### Advanced Risk Management
```env
MAX_DAILY_DD_PERCENT=0.05         # 5% daily drawdown limit
MAX_CONSECUTIVE_LOSSES=3          # Consecutive loss threshold
TRAILING_ATR_MULTIPLIER=1.5       # Trailing stop distance
MAX_DRAWDOWN_KILLSWITCH=0.15      # 15% total drawdown kill switch
MAX_EXPOSURE_TIME_PCT=0.8         # 80% max time in market
EQUITY_CAP_MULTIPLIER=0.1         # 10% max equity per trade
COOLDOWN_HOURS_AFTER_LOSS=4       # Hours to pause after large loss
```

### Execution Realism
```env
SLIPPAGE_BPS=5.0                  # Base slippage in basis points
MAKER_FEE_BPS=10.0                # Maker fee in basis points
TAKER_FEE_BPS=10.0                # Taker fee in basis points
LATENCY_MS=100                    # Network latency simulation
VOLATILITY_SLIPPAGE_MULTIPLIER=2.0 # ATR-based slippage scaling
DRY_RUN_MODE=False                # Safe testing mode
```

### Execution Reliability
```env
MAX_ORDER_RETRIES=3               # Order retry attempts
NETWORK_RETRY_BACKOFF_SECONDS=5   # Retry delay
MIN_NOTIONAL_USD=10               # Minimum order value
```

### 💎 Trade Quality & Cost Efficiency (New)
```env
# --- EXPOSURE ---
MAX_EXPOSURE_PERCENT=50.0         # Max % of recent signals that can be non-HOLD (e.g., 50 means max 50% trade density)

# --- REGIME ---
REGIME_ADX_THRESHOLD=25.0         # Minimum ADX value on 1h timeframe to confirm strong trend
REGIME_BBW_THRESHOLD=0.1          # Not directly used, but BBW expansion is checked

# --- STACK ---
STACK_FILTERS_REQUIRED=2          # Number of secondary alpha filters (CCI, VWAP) required to confirm a signal

# --- LIMITMAKER ---
MAKER_ONLY_MODE=False             # If True, use passive limit orders instead of market orders

# --- TIMEFILTER ---
ALLOWED_TRADING_START_HOUR=0      # UTC hour to start allowing trades (inclusive)
ALLOWED_TRADING_END_HOUR=23       # UTC hour to stop allowing trades (inclusive)

# --- SLIPPAGECUT ---
SLIPPAGE_CUT_THRESHOLD_BPS=10.0   # Maximum estimated slippage in basis points to allow a trade
```

### Exchange & Testing
```env
EXCHANGE_NAME=binance             # Exchange selection
ENABLE_STRESS_TESTING=False       # Stress test mode
VOLATILITY_SHOCK_MULTIPLIER=3.0   # Stress test volatility
GAP_SHOCK_PERCENTAGE=0.05         # Price gap simulation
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

## 🚀 Advanced Usage

### Enhanced Backtesting
```python
from src.backtesting.backtest import BacktestEngine
from src.backtesting.analyzer import Analyzer
from src.strategy.multi_tf import MultiTimeframeStrategy
from src.visualization.charts import ChartGenerator
from config.config import Config

# Initialize with enhanced features
config = Config()
strategy = MultiTimeframeStrategy(config)
engine = BacktestEngine(strategy, config)

# Run backtest with execution realism
results = engine.run_backtest('2023-01-01', '2023-12-31')
print(f"Total trades: {results['trades']}")
print(f"Final equity: ${results['final_equity']:.2f}")
print(f"Total fees: ${results['total_fees']:.2f}")
print(f"Total slippage: ${results['total_slippage_cost']:.2f}")

# Enhanced analysis
analyzer = Analyzer()
metrics = analyzer.analyze_trades('data/backtest_trades.csv')

# Professional visualizations
charts = ChartGenerator()
charts.plot_equity_curve_with_volatility_overlay('data/backtest_trades.csv')
charts.plot_drawdown_heatmap('data/backtest_trades.csv')
charts.plot_equity_vs_benchmark('data/backtest_trades.csv', benchmark_return=0.15)
```

### Robustness Testing
```python
from src.validation.robustness import RobustnessValidator

validator = RobustnessValidator(strategy, config)

# Walk-forward validation
wf_results = validator.walk_forward_validation('2023-01-01', '2023-12-31')
print(f"Consistency score: {wf_results['consistency_score']:.4f}")

# Monte Carlo simulation
mc_results = validator.monte_carlo_simulation(1000)
print(f"Probability of profit: {mc_results['probability_positive']:.2%}")

# Multi-symbol testing
ms_results = validator.multi_symbol_test(['BTCUSDT', 'ETHUSDT', 'BNBUSDT'])
charts.plot_multi_symbol_violin_comparison(ms_results)

# Parameter optimization
ps_results = validator.parameter_sensitivity_analysis()
charts.plot_parameter_heatmap(ps_results)
```

### Stress Testing
```python
# Comprehensive stress test suite
stress_results = validator.comprehensive_stress_test_suite('2023-01-01', '2023-12-31')
print(f"Overall resilience: {stress_results['resilience_grade']}")

# Individual stress tests
macro_results = validator.macro_regime_replay_test('2023-01-01', '2023-12-31')
volume_results = validator.volume_shock_simulation('2023-01-01', '2023-12-31')
gap_results = validator.price_gap_injection_test('2023-01-01', '2023-12-31')

# Visualize stress test impact
charts.plot_stress_test_overlay(stress_results, 'data/backtest_trades.csv')
```

### Live Trading with Monitoring
```python
from src.trading.executor import LiveExecutionEngine

# Initialize with enhanced monitoring
executor = LiveExecutionEngine(strategy, config)

# Monitor risk metrics in real-time
while True:
    risk_metrics = strategy.get_risk_metrics()
    print(f"Drawdown: {risk_metrics['current_drawdown']:.2%}")
    print(f"Exposure: {risk_metrics['exposure_ratio']:.2%}")
    print(f"Consecutive losses: {risk_metrics['consecutive_losses']}")
    print(f"Kill switch: {risk_metrics['killswitch_triggered']}")
    
    if risk_metrics['killswitch_triggered']:
        print("KILL SWITCH ACTIVATED - Trading halted")
        break
```

## Trade Logging Format

Both backtest and live trades are logged with identical structure:
```csv
timestamp,direction,position_size,entry_price,exit_price,pnl,holding_time,metadata
```

## 📊 Enhanced Performance Metrics

The enhanced analyzer provides comprehensive performance analysis:

### Core Metrics
- **Sharpe Ratio**: Risk-adjusted returns with rolling analysis
- **Sortino Ratio**: Downside deviation focus
- **Calmar Ratio**: Return vs maximum drawdown
- **Maximum Drawdown**: Peak-to-trough decline with recovery analysis
- **Compound Return**: Total return over period
- **Win Rate**: Percentage of profitable trades
- **Profit Factor**: Gross profit / gross loss ratio
- **Expectancy**: Expected value per trade

### Execution Cost Analysis
- **Total Fees**: Cumulative trading fees paid
- **Average Slippage**: Mean slippage in basis points
- **Execution Cost Impact**: Percentage impact on returns
- **Net Profit Margin**: Net PnL / Gross PnL ratio
- **Cost Breakdown**: Detailed fee and slippage analysis
- **Filter Impact Analysis**: Tracks the number of trades blocked by each filter (Exposure, Regime, Time, Slippage) and the estimated savings from passive order execution.

### Risk-Adjusted Metrics
- **Rolling Sharpe**: Time-series risk-adjusted performance
- **Rolling Drawdown**: Time-based drawdown analysis
- **Exposure Ratio**: Time in market percentage
- **Recovery Periods**: Drawdown recovery time analysis
- **Volatility Analysis**: Rolling PnL volatility

### Benchmark Comparison
- **Excess Return**: Strategy vs benchmark performance
- **Information Ratio**: Risk-adjusted excess return
- **Beta Analysis**: Strategy correlation with benchmark
- **Alpha Generation**: Risk-adjusted outperformance

## 🎨 Professional Visualizations

### Enhanced Equity Analysis
```python
charts = ChartGenerator()

# Equity curve with volatility overlay
charts.plot_equity_curve_with_volatility_overlay('data/backtest_trades.csv')

# Strategy vs benchmark comparison
charts.plot_equity_vs_benchmark('data/backtest_trades.csv', benchmark_return=0.15)
```

### Risk Visualization
```python
# Drawdown heatmap (weekly/monthly patterns)
charts.plot_drawdown_heatmap('data/backtest_trades.csv')

# Detailed drawdown analysis
charts.plot_drawdown_analysis('data/backtest_trades.csv')
```

### Performance Analysis
```python
# Rolling metrics (Sharpe, win rate, PnL)
charts.plot_rolling_metrics('data/backtest_trades.csv', window=20)

# Per-trade PnL distribution
charts.plot_pnl_scatter('data/backtest_trades.csv')
```

### Multi-Symbol & Parameter Analysis
```python
# Multi-symbol violin plot comparison
charts.plot_multi_symbol_violin_comparison(multi_symbol_results)

# Parameter sensitivity heatmap
charts.plot_parameter_heatmap(parameter_results)
```

### Stress Test Visualization
```python
# Stress test scenario overlays
charts.plot_stress_test_overlay(stress_results, 'data/backtest_trades.csv')
```

### Sample Visualization Output
```
Equity Curve with Volatility Overlay
====================================

Equity ($)     Volatility ($)
15000 |  /\      100 |    /\  
      | /  \         |   /  \ 
12000 |/    \     50 |  /    \
      |      \       | /      \
10000 |       \   0 |/        \
      Jan Mar May     Jan Mar May

Drawdown Heatmap (Monthly)
=========================
      Jan Feb Mar Apr May
2023  -2% -5% -1% -3% -0%
      🟩  🟥  🟨  🟧  🟩

Stress Test Results
==================
Normal Conditions:    +15.2%
Volume Shock:         +8.7%
Macro Regime Crisis:  -2.1%
Price Gaps:           +11.3%
Overall Resilience:   B+ (Good)
```

## 🏢 Enhanced Architecture

### Strategy Layer
- `StrategyBase`: Abstract interface with risk management hooks
- `MultiTimeframeStrategy`: Enhanced with dynamic stops, exposure tracking, and risk metrics

### Backtesting Layer
- `BacktestEngine`: Execution realism with slippage, fees, and latency simulation
- `BacktestExecutionSimulator`: Identical execution modeling to live trading
- `Analyzer`: Enhanced metrics, rolling analysis, and visualization hooks

### Trading Layer
- `ExchangeBase`: Abstract interface for multi-venue support
- `BinanceExchange`: Enhanced with order normalization and retry logic
- `ExchangeFactory`: Pluggable exchange architecture
- `LiveExecutionEngine`: Advanced monitoring and execution cost tracking
- `ExecutionSimulator`: Realistic slippage, fees, and latency modeling

### Validation Layer
- `RobustnessValidator`: Walk-forward, Monte Carlo, multi-symbol testing
- `Comprehensive Test Suite`: 50+ unit tests covering all components
- `Stress Testing`: Macro regime, volume shock, and price gap scenarios

### Visualization Layer
- `ChartGenerator`: Professional visualization suite with 10+ chart types
- `Enhanced Analytics`: Volatility overlays, heatmaps, and stress test visualization
- `Multi-Symbol Analysis`: Comparative performance visualization

### Utilities
- `Logger`: Enhanced timestamped logging with execution metrics
- `Data`: Multi-timeframe synchronization with drift detection
- `Config`: Comprehensive parameter management with validation

## Development Guidelines

1. **Parity Enforcement**: Strategy logic must be identical between backtest and live
2. **No Direct Exchange Access**: Strategy classes must not access exchange layer
3. **Comprehensive Logging**: All operations must be logged with timestamps
4. **Error Handling**: Robust exception handling for API failures
5. **Configuration Management**: All parameters externalized to config

## 🧪 Validation & Testing

### Comprehensive Test Suite
```bash
# Run all validation tests (50+ tests)
python tests/run_all_tests.py

# Individual test categories
python -m unittest tests.test_execution     # Order normalization, slippage, fees
python -m unittest tests.test_risk          # Kill switches, drawdown limits
python -m unittest tests.test_parity        # Backtest/live signal consistency
python -m unittest tests.test_fees_slippage # Execution cost validation
python -m unittest tests.test_visualization # Chart generation robustness
```

### Test Coverage
- **Execution Validation**: Order normalization, slippage modeling, fee calculation
- **Risk Management**: Kill switches, exposure limits, drawdown controls
- **Parity Validation**: Identical signals between backtest and live
- **Cost Impact**: PnL deformation under execution costs
- **Visualization**: Chart generation without crashes

### Robustness Testing
```python
# Walk-forward validation
validator.walk_forward_validation('2023-01-01', '2023-12-31')

# Monte Carlo simulation (1000 runs)
validator.monte_carlo_simulation(1000)

# Multi-symbol consistency
validator.multi_symbol_test(['BTCUSDT', 'ETHUSDT', 'BNBUSDT'])

# Parameter sensitivity
validator.parameter_sensitivity_analysis()
```

### Stress Testing
```python
# Macro regime testing (4 volatility scenarios)
validator.macro_regime_replay_test('2023-01-01', '2023-12-31')

# Volume shock simulation (4 liquidity scenarios)
validator.volume_shock_simulation('2023-01-01', '2023-12-31')

# Price gap injection (weekend/FOMC events)
validator.price_gap_injection_test('2023-01-01', '2023-12-31')

# Comprehensive stress suite with A-F grading
validator.comprehensive_stress_test_suite('2023-01-01', '2023-12-31')
```

## ⚠️ Risk Disclosures & Best Practices

### 🛡️ Built-in Safety Mechanisms
- **Kill Switch**: Automatic halt at 15% drawdown (configurable)
- **Daily Limits**: 5% daily drawdown protection
- **Exposure Caps**: Maximum 80% time in market
- **Position Limits**: Maximum 10% equity per trade
- **Cooldown Periods**: 4-hour pause after large losses
- **Consecutive Loss Protection**: Size reduction after 3 losses

### 📊 Expected Performance Impact
- **Execution Costs**: ~0.2-0.5% per round trip (fees + slippage)
- **Slippage Impact**: 5-15 bps depending on volatility
- **Fee Impact**: 10-20 bps per round trip
- **Latency Impact**: Minimal with 100ms simulation
- **Risk Controls**: May reduce returns but improve risk-adjusted metrics

### 🔍 Parity Guarantee
The system **guarantees identical signals** between backtest and live trading:
- Same data sources (Binance API)
- Same indicator calculations (TA library)
- Same risk management logic
- Same execution cost modeling
- Validated through comprehensive test suite

### 📝 Execution Cost Discussion
```
Typical Trade Cost Breakdown:
============================
Entry Slippage:    3-8 bps
Entry Fees:        10 bps
Exit Slippage:     3-8 bps  
Exit Fees:         10 bps
--------------------------
Total Cost:        26-36 bps per round trip

Impact on Strategy:
- Reduces gross returns by ~0.3% per trade
- Favors longer holding periods
- Penalizes high-frequency strategies
- Realistic performance expectations
```

## 🔧 Troubleshooting & Monitoring

### Common Issues & Solutions

#### Execution Issues
- **Order Failures**: Automatic retry with exponential backoff
- **Slippage Spikes**: Volatility-based slippage scaling active
- **Fee Discrepancies**: Maker/taker fee configuration in .env
- **Latency Problems**: Network timeout handling with retries

#### Risk Management Triggers
- **Kill Switch Activated**: Check `MAX_DRAWDOWN_KILLSWITCH` setting
- **Daily Limit Hit**: Review `MAX_DAILY_DD_PERCENT` configuration
- **Exposure Throttled**: Adjust `MAX_EXPOSURE_TIME_PCT` if needed
- **Cooldown Active**: Wait for `COOLDOWN_HOURS_AFTER_LOSS` to expire

#### Data Synchronization
- **Timestamp Drift**: Automatic drift detection and warnings
- **Missing Candles**: Robust data fetching with error handling
- **Indicator Errors**: TA library validation and fallback logic

### Monitoring Dashboard
```python
# Real-time risk monitoring
risk_metrics = strategy.get_risk_metrics()
print(f"""
=== RISK DASHBOARD ===
Drawdown:           {risk_metrics['current_drawdown']:.2%}
Exposure:           {risk_metrics['exposure_ratio']:.2%}
Consecutive Losses: {risk_metrics['consecutive_losses']}
Peak Equity:        ${risk_metrics['peak_equity']:,.2f}
Cooldown Active:    {risk_metrics['cooldown_active']}
Kill Switch:        {risk_metrics['killswitch_triggered']}
""")

# Execution cost tracking
print(f"""
=== EXECUTION COSTS ===
Total Fees:         ${executor.total_fees_paid:.2f}
Total Slippage:     ${executor.total_slippage_cost:.2f}
Failed Orders:      {executor.execution_metrics['failed_orders']}
""")
```

### Log Analysis
```bash
# Monitor live trading logs
tail -f logs/trading.log | grep -E "(ERROR|WARNING|Kill|Drawdown)"

# Analyze trade performance
python -c "
from src.backtesting.analyzer import Analyzer
analyzer = Analyzer()
metrics = analyzer.analyze_trades('data/live_trades.csv')
print(f'Sharpe: {metrics[\"sharpe_ratio\"]:.2f}')
print(f'Max DD: {metrics[\"max_drawdown\"]:.2%}')
print(f'Win Rate: {metrics[\"win_rate\"]:.2%}')
"
```

## Contributing

1. Follow existing code structure
2. Add comprehensive docstrings
3. Include unit tests for new features
4. Maintain backtest/live parity
5. Update documentation

## License

This project is for educational and testing purposes. Use at your own risk in live trading environments.