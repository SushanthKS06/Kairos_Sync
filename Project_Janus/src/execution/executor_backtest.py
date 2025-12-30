from typing import Dict, Any, Optional
import pandas as pd
from ..core.trade_intent import TradeIntent

class BacktestExecutor:
    """Simulated trade execution for backtesting"""
    
    def __init__(self, config):
        self.config = config
        self.current_price = None
        self.trade_id = 0
        
    def set_current_price(self, price: float):
        """Set current market price for simulation"""
        self.current_price = price
        
    def execute_trade(self, trade_intent: TradeIntent) -> Dict[str, Any]:
        """Simulate trade execution"""
        self.trade_id += 1
        
        execution_price = self.current_price
        if execution_price is None:
            execution_price = trade_intent.price or 50000.0  # Fallback price
            
        return {
            'trade_id': self.trade_id,
            'symbol': trade_intent.symbol,
            'action': trade_intent.action,
            'quantity': trade_intent.quantity,
            'price': execution_price,
            'timestamp': trade_intent.timestamp,
            'reason': trade_intent.reason,
            'status': 'FILLED'
        }
        
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current simulated price"""
        return self.current_price