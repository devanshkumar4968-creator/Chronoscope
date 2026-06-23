import pandas as pd

def detect_order_blocks(historical_df):
    """Scans for explosive moves, tags OBs, and deletes any that have already been mitigated (touched)."""
    obs = []
    if len(historical_df) < 2: return obs
    
    for i in range(1, len(historical_df) - 1):
        prev = historical_df.iloc[i-1]
        curr = historical_df.iloc[i]
        
        # Massive Institutional Move (Body > 1.5x ATR)
        body = abs(curr['close'] - curr['open'])
        threshold = (curr['atr'] * 1.5) if not pd.isna(curr['atr']) else 0
        
        if body > threshold and threshold > 0:
            ob = None
            # Bullish OB
            if curr['close'] > curr['open'] and prev['close'] < prev['open']:
                ob = {'type': 'BULLISH', 'top': prev['high'], 'bottom': prev['low']}
            # Bearish OB
            elif curr['close'] < curr['open'] and prev['close'] > prev['open']:
                ob = {'type': 'BEARISH', 'top': prev['high'], 'bottom': prev['low']}
                
            if ob:
                # --- THE MITIGATION FILTER ---
                # Check every candle AFTER the block was created. 
                # If any candle tapped it, the bank's orders are gone. Do not use it.
                is_mitigated = False
                for j in range(i + 1, len(historical_df)):
                    test_candle = historical_df.iloc[j]
                    if ob['type'] == 'BULLISH' and test_candle['low'] <= ob['top']:
                        is_mitigated = True
                        break
                    elif ob['type'] == 'BEARISH' and test_candle['high'] >= ob['bottom']:
                        is_mitigated = True
                        break
                
                if not is_mitigated:
                    obs.append(ob)
                
    # Return the 5 most recent UNMITIGATED blocks
    return obs[-5:]

def check_ob_tap(current_candle, obs):
    """Checks if the current price is perfectly tapping into an UNMITIGATED bank Order Block."""
    for ob in reversed(obs): 
        if ob['type'] == 'BULLISH':
            # Price dips into the block
            if current_candle['low'] <= ob['top'] and current_candle['close'] >= ob['bottom']:
                return "BULLISH_TAP"
        elif ob['type'] == 'BEARISH':
            # Price rallies into the block
            if current_candle['high'] >= ob['bottom'] and current_candle['close'] <= ob['top']:
                return "BEARISH_TAP"
    return "NONE"