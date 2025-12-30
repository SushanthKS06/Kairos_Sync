import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import pandas as pd
from config.config import Config

class TradeMatcher:
    """Validates trade parity between backtest and live trading"""
    
    def __init__(self):
        self.config = Config()
        
    def compare_trades(self):
        """Compare backtest and live trades"""
        print("=== TRADE MATCHING ANALYSIS ===")
        
        # Load trade files
        backtest_trades = self._load_trades(self.config.BACKTEST_TRADES_FILE, "BACKTEST")
        live_trades = self._load_trades(self.config.LIVE_TRADES_FILE, "LIVE")
        
        if backtest_trades is None or live_trades is None:
            return
            
        # Compare trade counts
        self._compare_trade_counts(backtest_trades, live_trades)
        
        # Compare trade directions
        self._compare_trade_directions(backtest_trades, live_trades)
        
        # Compare timing patterns
        self._compare_timing_patterns(backtest_trades, live_trades)
        
        print("\n=== ANALYSIS COMPLETE ===")
        
    def _load_trades(self, filepath: str, source: str) -> pd.DataFrame:
        """Load trades from CSV file"""
        try:
            if not os.path.exists(filepath):
                print(f"WARNING: {source} trades file not found: {filepath}")
                return None
                
            df = pd.read_csv(filepath)
            if df.empty:
                print(f"WARNING: {source} trades file is empty")
                return None
                
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            print(f"{source} trades loaded: {len(df)} trades")
            return df
            
        except Exception as e:
            print(f"ERROR loading {source} trades: {e}")
            return None
            
    def _compare_trade_counts(self, backtest_df: pd.DataFrame, live_df: pd.DataFrame):
        """Compare total trade counts"""
        print(f"\n--- TRADE COUNT COMPARISON ---")
        print(f"Backtest trades: {len(backtest_df)}")
        print(f"Live trades: {len(live_df)}")
        
        diff = abs(len(backtest_df) - len(live_df))
        if diff == 0:
            print("✓ PASS: Trade counts match exactly")
        elif diff <= 2:
            print(f"⚠ ACCEPTABLE: Trade count difference of {diff} (within tolerance)")
        else:
            print(f"✗ FAIL: Trade count difference of {diff} exceeds tolerance")
            
    def _compare_trade_directions(self, backtest_df: pd.DataFrame, live_df: pd.DataFrame):
        """Compare trade direction distributions"""
        print(f"\n--- TRADE DIRECTION COMPARISON ---")
        
        bt_directions = backtest_df['action'].value_counts()
        live_directions = live_df['action'].value_counts()
        
        print("Backtest directions:")
        for action, count in bt_directions.items():
            print(f"  {action}: {count}")
            
        print("Live directions:")
        for action, count in live_directions.items():
            print(f"  {action}: {count}")
            
        # Check if direction ratios are similar
        for action in ['BUY', 'SELL', 'CLOSE']:
            bt_count = bt_directions.get(action, 0)
            live_count = live_directions.get(action, 0)
            
            if bt_count > 0 or live_count > 0:
                diff = abs(bt_count - live_count)
                if diff <= 1:
                    print(f"✓ {action}: Counts match (diff: {diff})")
                else:
                    print(f"⚠ {action}: Count difference of {diff}")
                    
    def _compare_timing_patterns(self, backtest_df: pd.DataFrame, live_df: pd.DataFrame):
        """Compare timing patterns"""
        print(f"\n--- TIMING PATTERN COMPARISON ---")
        
        if len(backtest_df) == 0 or len(live_df) == 0:
            print("Cannot compare timing - insufficient data")
            return
            
        # Compare trade frequency (trades per day)
        bt_days = (backtest_df['timestamp'].max() - backtest_df['timestamp'].min()).days + 1
        live_days = (live_df['timestamp'].max() - live_df['timestamp'].min()).days + 1
        
        bt_freq = len(backtest_df) / bt_days if bt_days > 0 else 0
        live_freq = len(live_df) / live_days if live_days > 0 else 0
        
        print(f"Backtest frequency: {bt_freq:.2f} trades/day")
        print(f"Live frequency: {live_freq:.2f} trades/day")
        
        if abs(bt_freq - live_freq) <= 0.5:
            print("✓ PASS: Trade frequencies are similar")
        else:
            print("⚠ Trade frequencies differ significantly")
            
if __name__ == "__main__":
    matcher = TradeMatcher()
    matcher.compare_trades()