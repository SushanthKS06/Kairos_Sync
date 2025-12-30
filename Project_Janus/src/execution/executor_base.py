from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pandas as pd
from ..core.trade_intent import TradeIntent

class ExecutorBase(ABC):
    """Base class for trade execution"""
    
    def __init__(self, config):
        self.config = config
        
    @abstractmethod
    def execute_trade(self, trade_intent: TradeIntent) -> Dict[str, Any]:
        """Execute a trade intent and return execution details"""
        pass
        
    @abstractmethod
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current market price"""
        pass