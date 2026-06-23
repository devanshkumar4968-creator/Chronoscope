import pandas as pd

# ==========================================
# BRAIN 1: ORDER BLOCK (CRYPTO)
# ==========================================
OB_WEIGHTS = {
    'ema_bullish': 10, 'ema_bearish': -10, 'strong_trend_adx': 15,
    'institutional_bull_tap': 50, 'institutional_bear_tap': -50,
    'macro_aligned': 20, 'macro_against': -40
}

def calculate_ob_probability(latest_candle, ema_state, adx_state, ob_tap_state, macro_trend):
    raw_score = 50 
    if ema_state == 'bullish': raw_score += OB_WEIGHTS['ema_bullish']
    elif ema_state == 'bearish': raw_score += OB_WEIGHTS['ema_bearish']
    if adx_state == 'strong_trend': raw_score += OB_WEIGHTS['strong_trend_adx']
        
    if ob_tap_state == "BULLISH_TAP": raw_score += OB_WEIGHTS['institutional_bull_tap']
    elif ob_tap_state == "BEARISH_TAP": raw_score += OB_WEIGHTS['institutional_bear_tap']

    if ob_tap_state == "BULLISH_TAP" or ema_state == 'bullish':
        if macro_trend == 'bullish': raw_score += OB_WEIGHTS['macro_aligned']
        elif macro_trend == 'bearish': raw_score += OB_WEIGHTS['macro_against']
    elif ob_tap_state == "BEARISH_TAP" or ema_state == 'bearish':
        if macro_trend == 'bearish': raw_score += OB_WEIGHTS['macro_aligned']
        elif macro_trend == 'bullish': raw_score += OB_WEIGHTS['macro_against']

    return max(0, min(100, raw_score)), []

# ==========================================
# BRAIN 2: BREAKOUT (EQUITIES)
# ==========================================
BRK_WEIGHTS = {
    'ema_bullish': 10, 'ema_bearish': -10, 'strong_trend_adx': 25,
    'choppy_market': -35, 'real_bullish_breakout': 25, 'real_bearish_breakout': -25,
    'fake_breakout_detected': -45, 'macro_aligned': 30, 'macro_against': -40
}

def calculate_breakout_probability(latest_candle, ema_state, adx_state, structure_state, breakout_state, macro_trend):
    raw_score = 50 
    if ema_state == 'bullish': raw_score += BRK_WEIGHTS['ema_bullish']
    elif ema_state == 'bearish': raw_score += BRK_WEIGHTS['ema_bearish']
    if adx_state == 'strong_trend': raw_score += BRK_WEIGHTS['strong_trend_adx']
    if "CONSOLIDATION" in structure_state: raw_score += BRK_WEIGHTS['choppy_market']
        
    if "REAL Bullish" in breakout_state: raw_score += BRK_WEIGHTS['real_bullish_breakout']
    elif "REAL Bearish" in breakout_state: raw_score += BRK_WEIGHTS['real_bearish_breakout']
    elif "FAKE" in breakout_state: raw_score += BRK_WEIGHTS['fake_breakout_detected']

    if "BULLISH" in breakout_state or ema_state == 'bullish':
        if macro_trend == 'bullish': raw_score += BRK_WEIGHTS['macro_aligned']
        elif macro_trend == 'bearish': raw_score += BRK_WEIGHTS['macro_against']
    elif "BEARISH" in breakout_state or ema_state == 'bearish':
        if macro_trend == 'bearish': raw_score += BRK_WEIGHTS['macro_aligned']
        elif macro_trend == 'bullish': raw_score += BRK_WEIGHTS['macro_against']

    return max(0, min(100, raw_score)), []