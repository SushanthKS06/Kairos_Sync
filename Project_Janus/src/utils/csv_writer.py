import csv
import os
from typing import Dict, Any
from datetime import datetime

class CSVWriter:
    """Handles CSV writing for trade logs"""
    
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.headers = [
            'trade_id', 'timestamp', 'symbol', 'action', 
            'quantity', 'price', 'reason', 'status'
        ]
        self._ensure_file_exists()
        
    def _ensure_file_exists(self):
        """Create CSV file with headers if it doesn't exist"""
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
        
        if not os.path.exists(self.filepath):
            with open(self.filepath, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(self.headers)
                
    def write_trade(self, trade_data: Dict[str, Any]):
        """Write trade data to CSV"""
        try:
            with open(self.filepath, 'a', newline='') as f:
                writer = csv.writer(f)
                
                row = [
                    trade_data.get('trade_id', ''),
                    trade_data.get('timestamp', ''),
                    trade_data.get('symbol', ''),
                    trade_data.get('action', ''),
                    trade_data.get('quantity', ''),
                    trade_data.get('price', ''),
                    trade_data.get('reason', ''),
                    trade_data.get('status', '')
                ]
                
                writer.writerow(row)
                
        except Exception as e:
            print(f"Error writing trade to CSV: {e}")
            
    def read_trades(self) -> list:
        """Read all trades from CSV"""
        trades = []
        try:
            with open(self.filepath, 'r') as f:
                reader = csv.DictReader(f)
                trades = list(reader)
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"Error reading trades from CSV: {e}")
            
        return trades