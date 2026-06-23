import pandas as pd
import ta
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.cache_manager import load_from_cache

def add_indicators(df):
    """Calculates all Phase 2 technical indicators."""
    if df is None or df.empty:
        return df
        
    df = df.copy()
        
    # 1. TREND: EMAs 
    df['ema_9'] = ta.trend.ema_indicator(df['close'], window=9)
    df['ema_21'] = ta.trend.ema_indicator(df['close'], window=21)
    df['ema_50'] = ta.trend.ema_indicator(df['close'], window=50)
    df['ema_200'] = ta.trend.ema_indicator(df['close'], window=200)
    
    # VWAP (Volume Weighted Average Price)
    df['vwap'] = ta.volume.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume'])
    
    # 2. MOMENTUM: RSI, ADX, MACD
    df['rsi'] = ta.momentum.rsi(df['close'], window=14)
    df['adx'] = ta.trend.adx(df['high'], df['low'], df['close'], window=14)
    df['macd_hist'] = ta.trend.macd_diff(df['close'])
    
    # 3. VOLATILITY & VOLUME: ATR and OBV
    df['atr'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=14)
    df['obv'] = ta.volume.on_balance_volume(df['close'], df['volume'])
    #new: 20-bar Volume Average for Breakout Validation
    df['vol_sma_20'] = df['volume'].rolling(window=20).mean()
    return df

# ==========================================
# RULE ENGINE (Translating numbers to logic)
# ==========================================

def get_ema_alignment(row):
    """Checks if EMAs are stacked in a bullish or bearish order."""
    if pd.isna(row['ema_200']): # Needs 200 candles to calculate
        return 'calculating...'
        
    if row['ema_9'] > row['ema_21'] > row['ema_50'] > row['ema_200']:
        return 'bullish'
    elif row['ema_9'] < row['ema_21'] < row['ema_50'] < row['ema_200']:
        return 'bearish'
    else:
        return 'tangled'

def get_rsi_state(rsi_value):
    """Scores RSI relative position."""
    if pd.isna(rsi_value): return 'none'
    if rsi_value > 60: return 'bullish'
    if rsi_value < 40: return 'bearish'
    return 'neutral'

def get_adx_regime(adx_value):
    """Classifies the strength of the current trend."""
    if pd.isna(adx_value): return 'none'
    if adx_value > 25: return 'strong_trend'
    if adx_value > 20: return 'moderate_trend'
    return 'choppy/ranging'

def calculate_trade_levels(current_price, atr_value, position_type="long"):
    """
    Calculates Stop-Loss and Take-Profit based on current market volatility (ATR).
    UPDATED: Tighter Risk/Reward (SL = 1.2x, TP = 2.0x) to lock in profits faster.
    """
    if pd.isna(atr_value) or atr_value == 0:
        return None, None
        
    sl_distance = 1.2 * atr_value
    tp_distance = 2.0 * atr_value
    
    if position_type == "long":
        stop_loss = current_price - sl_distance
        take_profit = current_price + tp_distance
    else: # short position
        stop_loss = current_price + sl_distance
        take_profit = current_price - tp_distance
        
    return stop_loss, take_profit

# ==========================================
# QUICK TEST
# ==========================================
if __name__ == "__main__":
    print("Testing Full Indicator & Rule Engine...")
    
    symbol = "BTC/USDT"
    tf = "15m"
    df = load_from_cache(symbol, tf)
    
    if df is not None:
        print("Calculating all indicators...")
        df_with_indicators = add_indicators(df)
        
        # Grab the very last row (the current candle) to evaluate
        latest_candle = df_with_indicators.iloc[-1]
        
        print(f"\n--- Current Market State for {symbol} ({tf}) ---")
        print(f"Close Price:   {latest_candle['close']}")
        print(f"EMA Alignment: {get_ema_alignment(latest_candle).upper()}")
        print(f"RSI State:     {get_rsi_state(latest_candle['rsi']).upper()} ({latest_candle['rsi']:.1f})")
        print(f"ADX Regime:    {get_adx_regime(latest_candle['adx']).upper()} ({latest_candle['adx']:.1f})")
        
        # Calculate and print trade levels for a hypothetical 'Long' (buy) setup
        sl, tp = calculate_trade_levels(latest_candle['close'], latest_candle['atr'], "long")
        if sl and tp:
            print(f"\n--- Suggested Trade Levels (Long) ---")
            print(f"Entry:         {latest_candle['close']:.2f}")
            print(f"Stop-Loss:     {sl:.2f} (1.5x ATR)")
            print(f"Take-Profit:   {tp:.2f} (2.5x ATR)")
    else:
        print("Error: Could not load data.")