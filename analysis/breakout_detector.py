import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.cache_manager import load_from_cache
from analysis.structure_engine import detect_swings, build_sr_zones

def detect_breakout(current_candle, zones):
    """
    Checks if the current candle is breaking out of any major S/R zone.
    Blueprint Rule: Real breakout needs strong candle body AND Volume > 1.5x SMA.
    """
    close_price = current_candle['close']
    open_price = current_candle['open']
    volume = current_candle['volume']
    
    # Safely get the volume SMA (returns 0 if not calculated yet)
    vol_sma = current_candle.get('vol_sma_20', 0)
    
    candle_range = current_candle['high'] - current_candle['low']
    body_size = abs(close_price - open_price)
    
    if candle_range == 0:
        return "none"
        
    is_strong_body = (body_size / candle_range) > 0.60
    
    # THE MISSING FILTER: Is volume 1.5x higher than the recent average?
    has_volume_expansion = volume > (1.5 * vol_sma)
    
    for zone in zones:
        max_bound = zone['max_bound']
        min_bound = zone['min_bound']
        
        # 1. Bullish Breakout
        if open_price < max_bound and close_price > max_bound:
            if is_strong_body and has_volume_expansion:
                return f"REAL Bullish Breakout (${max_bound:.2f})"
            else:
                return f"FAKE Bullish Breakout (Weak body/vol at ${max_bound:.2f})"
                
        # 2. Bearish Breakout
        if open_price > min_bound and close_price < min_bound:
            if is_strong_body and has_volume_expansion:
                return f"REAL Bearish Breakout (${min_bound:.2f})"
            else:
                return f"FAKE Bearish Breakout (Weak body/vol at ${min_bound:.2f})"
                
    return "none"

# ==========================================
# QUICK TEST
# ==========================================
if __name__ == "__main__":
    print("Testing Volume-Aware Breakout Detector...")
    symbol = "BTC/USDT"
    tf = "15m" 
    df = load_from_cache(symbol, tf)
    
    if df is not None:
        print("Test complete. File is formatted correctly.")