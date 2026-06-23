import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.cache_manager import load_from_cache

def detect_swings(df, n=5):
    """Scans the chart to find Swing Highs (peaks) and Swing Lows (valleys)."""
    if df is None or df.empty:
        return df
        
    df = df.copy()
    df['is_swing_high'] = False
    df['is_swing_low'] = False
    
    for i in range(n, len(df) - n):
        window_highs = df['high'].iloc[i-n : i+n+1]
        window_lows = df['low'].iloc[i-n : i+n+1]
        
        if df['high'].iloc[i] == window_highs.max():
            df.at[df.index[i], 'is_swing_high'] = True
            
        if df['low'].iloc[i] == window_lows.min():
            df.at[df.index[i], 'is_swing_low'] = True
            
    return df

def build_sr_zones(df, threshold=0.003):
    """Groups nearby swing points into Support/Resistance zones."""
    if df is None or df.empty:
        return []

    highs = df[df['is_swing_high']]['high'].tolist()
    lows = df[df['is_swing_low']]['low'].tolist()
    all_swings = sorted(highs + lows)
    
    if not all_swings:
        return []

    zones = []
    current_cluster = [all_swings[0]]

    for price in all_swings[1:]:
        cluster_avg = sum(current_cluster) / len(current_cluster)
        if abs(price - cluster_avg) / cluster_avg <= threshold:
            current_cluster.append(price)
        else:
            zones.append({
                'price_level': sum(current_cluster) / len(current_cluster),
                'touches': len(current_cluster),
                'min_bound': min(current_cluster),
                'max_bound': max(current_cluster)
            })
            current_cluster = [price]

    if current_cluster:
        zones.append({
            'price_level': sum(current_cluster) / len(current_cluster),
            'touches': len(current_cluster),
            'min_bound': min(current_cluster),
            'max_bound': max(current_cluster)
        })

    zones = sorted(zones, key=lambda x: x['touches'], reverse=True)
    return zones

def classify_market_structure(df_with_swings):
    """
    Classifies the current trend based on the sequence of recent swings.
    Bullish = Higher Highs (HH) & Higher Lows (HL)
    Bearish = Lower Highs (LH) & Lower Lows (LL)
    """
    if df_with_swings is None or df_with_swings.empty:
        return "unknown"
        
    # Extract chronological lists of the high and low swing prices
    highs = df_with_swings[df_with_swings['is_swing_high']]['high'].tolist()
    lows = df_with_swings[df_with_swings['is_swing_low']]['low'].tolist()
    
    # We need at least 2 highs and 2 lows to establish a sequence
    if len(highs) < 2 or len(lows) < 2:
        return "insufficient_data"
        
    # Grab the two most recent highs and lows
    last_high, prev_high = highs[-1], highs[-2]
    last_low, prev_low = lows[-1], lows[-2]
    
    # Compare them
    if last_high > prev_high and last_low > prev_low:
        return "BULLISH (Higher Highs, Higher Lows)"
    elif last_high < prev_high and last_low < prev_low:
        return "BEARISH (Lower Highs, Lower Lows)"
    else:
        return "CONSOLIDATION (Mixed Swings / Choppy)"

# ==========================================
# QUICK TEST
# ==========================================
if __name__ == "__main__":
    print("Testing Structure Engine...")
    
    # Let's test this on Indian Stocks this time! 
    # (Make sure your scanner loop fetched this data earlier)
    symbol = "RELIANCE.NS"
    tf = "15m" 
    
    df = load_from_cache(symbol, tf)
    
    if df is not None:
        print(f"Scanning {len(df)} candles for {symbol}...\n")
        
        df_with_swings = detect_swings(df, n=5)
        sr_zones = build_sr_zones(df_with_swings, threshold=0.003)
        structure_state = classify_market_structure(df_with_swings)
        
        print(f"--- Market Structure Analysis: {symbol} ({tf}) ---")
        print(f"Current Structure: {structure_state}\n")
        
        print("--- Top 3 S/R Zones ---")
        for i, zone in enumerate(sr_zones[:3]):
            print(f"Zone {i+1}: ${zone['price_level']:.2f} | Touches: {zone['touches']}")
    else:
        print(f"Error: Could not load data for {symbol}. Try changing the test symbol back to BTC/USDT if Reliance isn't cached.")