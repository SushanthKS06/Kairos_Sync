from dataclasses import dataclass
from typing import Optional
import pandas as pd

@dataclass
class TradeIntent:
    """Represents a trading intention"""
    action: str  # 'BUY', 'SELL', 'CLOSE'
    symbol: str
    quantity: float
    timestamp: pd.Timestamp
    price: Optional[float] = None
    reason: str = ""
    
    def __post_init__(self):
        if self.action not in ['BUY', 'SELL', 'CLOSE']:
            raise ValueError(f"Invalid action: {self.action}")
            
    @property
    def is_entry(self) -> bool:
        return self.action in ['BUY', 'SELL']
        
    @property
    def is_exit(self) -> bool:
        return self.action == 'CLOSE'