from dataclasses import dataclass
from typing import Optional
import pandas as pd

@dataclass
class PositionState:
    """Tracks current position state"""
    is_long: bool = False
    is_short: bool = False
    entry_price: Optional[float] = None
    entry_time: Optional[pd.Timestamp] = None
    quantity: float = 0.0
    entry_bar_count: int = 0
    
    @property
    def has_position(self) -> bool:
        return self.is_long or self.is_short
        
    def open_long(self, price: float, timestamp: pd.Timestamp, quantity: float):
        self.is_long = True
        self.is_short = False
        self.entry_price = price
        self.entry_time = timestamp
        self.quantity = quantity
        self.entry_bar_count = 0
        
    def open_short(self, price: float, timestamp: pd.Timestamp, quantity: float):
        self.is_short = True
        self.is_long = False
        self.entry_price = price
        self.entry_time = timestamp
        self.quantity = quantity
        self.entry_bar_count = 0
        
    def close_position(self):
        self.is_long = False
        self.is_short = False
        self.entry_price = None
        self.entry_time = None
        self.quantity = 0.0
        self.entry_bar_count = 0
        
    def increment_bar_count(self):
        self.entry_bar_count += 1