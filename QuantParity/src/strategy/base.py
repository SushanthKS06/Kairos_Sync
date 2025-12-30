"""
Abstract base class for trading strategies.
"""

from abc import ABC, abstractmethod
import pandas as pd
from typing import Tuple, Dict, Any

class StrategyBase(ABC):
    """Abstract base class defining the strategy interface."""
    
    def __init__(self, config):
        """Initialize strategy with configuration."""
        self.config = config
        self.current_data = None
    
    @abstractmethod
    def prepare_data(self, df_15m: pd.DataFrame, df_1h: pd.DataFrame) -> pd.DataFrame:
        """Prepare and synchronize multi-timeframe data with indicators."""
        pass
    
    @abstractmethod
    def generate_signal(self) -> str:
        """Generate trading signal: 'LONG', 'SHORT', or 'HOLD'."""
        pass
    
    @abstractmethod
    def compute_position_size(self, equity: float) -> float:
        """Compute position size based on equity and risk parameters."""
        pass
    
    @abstractmethod
    def compute_stop_loss_tp(self, entry_price: float, direction: str) -> Tuple[float, float]:
        """Compute stop loss and take profit levels."""
        pass