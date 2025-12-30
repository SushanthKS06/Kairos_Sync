from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pandas as pd

class StrategyBase(ABC):
    """Base class for all trading strategies"""
    
    def __init__(self, config):
        self.config = config
        
    @abstractmethod
    def initialize(self, data: Dict[str, pd.DataFrame]):
        """Initialize strategy with historical data"""
        pass
        
    @abstractmethod
    def on_bar(self, timestamp: pd.Timestamp, data: Dict[str, pd.Series]) -> Optional[Any]:
        """Process new bar data and return trade intent if any"""
        pass