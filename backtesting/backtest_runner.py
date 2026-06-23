import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.cache_manager import load_from_cache
from analysis.indicator_engine import add_indicators, get_ema_alignment, get_adx_regime, calculate_trade_levels
from analysis.order_block_engine import detect_order_blocks, check_ob_tap
from analysis.structure_engine import detect_swings, build_sr_zones, classify_market_structure
from analysis.breakout_detector import detect_breakout
from analysis.probability_engine import calculate_ob_probability, calculate_breakout_probability
from config.asset_profiles import PROFILES

def run_backtest(symbol, timeframe):
    df = load_from_cache(symbol, timeframe)
    
    if df is None: 
        print(f"⚠️ No cached data found for {symbol}. Skipping.")
        return [] # <--- Fix: Return a single empty trade_log

    df = add_indicators(df)
    df = detect_swings(df)

    trade_log = []
    active_trade = None

    for i in range(250, len(df)):
        current_candle = df.iloc[i]

        # 1. IDENTIFY ASSET STRATEGY
        asset_profile = PROFILES.get(symbol, {"strategy": "BREAKOUT"}) 
        strategy = asset_profile["strategy"]

        # --- MANAGE ACTIVE TRADE (DYNAMIC MANAGEMENT) ---
        if active_trade:
            ema = get_ema_alignment(current_candle)
            adx = get_adx_regime(current_candle['adx'])
            macro_trend = "bullish" if current_candle['close'] > current_candle['ema_200'] else "bearish"
            
            # Re-evaluate the market to see if we should Panic Sell
            if strategy == "ORDER_BLOCK":
                historical_candles = df.iloc[:i]
                active_obs = detect_order_blocks(historical_candles)
                ob_tap = check_ob_tap(current_candle, active_obs)
                current_prob, _ = calculate_ob_probability(current_candle, ema, adx, ob_tap, macro_trend)
            else:
                historical_swings = df.iloc[:i-5]
                zones = build_sr_zones(historical_swings)
                structure = classify_market_structure(historical_swings)
                breakout = detect_breakout(current_candle, zones)
                current_prob, _ = calculate_breakout_probability(current_candle, ema, adx, structure, breakout, macro_trend)

            # ==========================================
            # BULLISH DYNAMIC MANAGEMENT
            # ==========================================
            if active_trade['type'] == 'BULLISH':
                if current_prob <= 30: # The Panic Button
                    active_trade['exit_price'] = current_candle['close']
                    trade_log.append(active_trade)
                    active_trade = None
                    continue

                # Continuous Margin Trailing (1.5x ATR below Highest High)
                new_sl = current_candle['high'] - (1.5 * current_candle['atr'])
                active_trade['sl'] = max(active_trade['sl'], new_sl) 
                
                if current_candle['low'] <= active_trade['sl']:
                    active_trade['exit_price'] = active_trade['sl']
                    trade_log.append(active_trade)
                    active_trade = None
                    continue

            # ==========================================
            # BEARISH DYNAMIC MANAGEMENT
            # ==========================================
            elif active_trade['type'] == 'BEARISH':
                if current_prob >= 70: # The Panic Button
                    active_trade['exit_price'] = current_candle['close']
                    trade_log.append(active_trade)
                    active_trade = None
                    continue

                # Continuous Margin Trailing (1.5x ATR above Lowest Low)
                new_sl = current_candle['low'] + (1.5 * current_candle['atr'])
                active_trade['sl'] = min(active_trade['sl'], new_sl)
                
                if current_candle['high'] >= active_trade['sl']:
                    active_trade['exit_price'] = active_trade['sl']
                    trade_log.append(active_trade)
                    active_trade = None
                    continue
            continue # If we are in a trade, skip the section below!

        # --- ASSET ROUTING & SETUP LOGIC (FINDING NEW TRADES) ---
        historical_candles = df.iloc[:i]
        macro_trend = "bullish" if current_candle['close'] > current_candle['ema_200'] else "bearish"
        ema = get_ema_alignment(current_candle)
        adx = get_adx_regime(current_candle['adx'])
        
        prob = 50 # Default Safe Score
        
        if strategy == "ORDER_BLOCK":
            active_obs = detect_order_blocks(historical_candles)
            ob_tap = check_ob_tap(current_candle, active_obs)
            prob, _ = calculate_ob_probability(current_candle, ema, adx, ob_tap, macro_trend)
            
        elif strategy == "BREAKOUT":
            historical_swings = df.iloc[:i-5]
            zones = build_sr_zones(historical_swings)
            structure = classify_market_structure(historical_swings)
            breakout = detect_breakout(current_candle, zones)
            prob, _ = calculate_breakout_probability(current_candle, ema, adx, structure, breakout, macro_trend)

        # --- TIME OF DAY FILTER ---
        is_safe_time = True
        hour = current_candle['timestamp'].hour
        minute = current_candle['timestamp'].minute
        
        if ".NS" in symbol:
            if hour == 9 and minute <= 30:
                is_safe_time = False
        else:
            if hour == 0 and minute <= 30:
                is_safe_time = False

        # --- EXECUTE TRADE ---
        if prob >= 70 and is_safe_time:
            sl, tp = calculate_trade_levels(current_candle['close'], current_candle['atr'], "long")
            if sl:
                active_trade = {
                    'type': 'BULLISH', 'sl': sl, 'initial_sl': sl, 
                    'entry_price': current_candle['close'],
                    'entry_time': current_candle['timestamp']
                }
        elif prob <= 30 and is_safe_time:
            sl, tp = calculate_trade_levels(current_candle['close'], current_candle['atr'], "short")
            if sl:
                active_trade = {
                    'type': 'BEARISH', 'sl': sl, 'initial_sl': sl, 
                    'entry_price': current_candle['close'],
                    'entry_time': current_candle['timestamp']
                }

    # --- CALCULATE R-MULTIPLE (PROFIT) FOR EACH TRADE ---
    for t in trade_log:
        initial_risk = abs(t['entry_price'] - t['initial_sl'])
        if initial_risk == 0: initial_risk = 0.0001 # Prevent division by zero
        
        # Calculate actual profit distance
        if t['type'] == 'BULLISH':
            profit_distance = t['exit_price'] - t['entry_price']
        else:
            profit_distance = t['entry_price'] - t['exit_price']
            
        # Divide profit by risk to get the "R-Multiple"
        t['R'] = profit_distance / initial_risk

    wins = [t for t in trade_log if t['R'] > 0]
    
    win_rate = (len(wins) / len(trade_log) * 100) if trade_log else 0
    net_r = sum(t['R'] for t in trade_log)
    
    print(f"{symbol:>12} | Trades: {len(trade_log):>3} | WR: {win_rate:.1f}% | Net R: {net_r:+.2f}R")
    
    return trade_log

if __name__ == "__main__":
    from config.asset_profiles import PROFILES
    
    print("🚀 Starting Elite Portfolio Backtest Simulation...\n")
    print("SYMBOL       | TRADES | WIN RATE | NET R-MULTIPLE")
    print("-" * 55)
    
    # Automatically test everything in our config
    portfolio = list(PROFILES.keys())
    tf = "15m"
    
    total_trades = 0
    total_wins = 0
    total_net_r = 0.0
    
    for symbol in portfolio:
        t_log = run_backtest(symbol, tf)
        total_trades += len(t_log)
        total_wins += len([t for t in t_log if t['R'] > 0])
        total_net_r += sum(t['R'] for t in t_log)
        
    portfolio_wr = (total_wins / total_trades * 100) if total_trades else 0
    
    print("-" * 55)
    print(f"PORTFOLIO    | Trades: {total_trades:>3} | WR: {portfolio_wr:.1f}% | Net R: {total_net_r:+.2f}R")
    
    # Calculate Monetary Value (Assuming ₹2,000 Risk per trade)
    risk_per_trade_inr = 2000
    estimated_profit_inr = total_net_r * risk_per_trade_inr
    
    print("=" * 55)
    print(f"💰 ESTIMATED NET PNL (₹2,000 Risk/Trade): ₹ {estimated_profit_inr:,.2f}")
    print("=" * 55)