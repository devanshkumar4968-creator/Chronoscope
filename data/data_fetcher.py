import ccxt
import pandas as pd
import yfinance as yf
import sys
import os

# Link to config folder
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.api_keys import BINANCE_TESTNET_API_KEY, BINANCE_TESTNET_SECRET

# ==========================================
# CRYPTO FETCHER (Binance)
# ==========================================
def get_binance_client():
    """Initializes and returns the CCXT Binance client connected to Testnet."""
    exchange = ccxt.binance({
        'apiKey': BINANCE_TESTNET_API_KEY,
        'secret': BINANCE_TESTNET_SECRET,
        'enableRateLimit': True,
    })
    exchange.set_sandbox_mode(True) 
    return exchange

def fetch_crypto_ohlcv(exchange, symbol, timeframe, limit=100):
    """Fetches historical crypto data and formats it."""
    try:
        raw_data = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        df = pd.DataFrame(raw_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as e:
        print(f"Error fetching crypto data for {symbol}: {e}")
        return None

# ==========================================
# STOCK FETCHER (Yahoo Finance - India/US)
# ==========================================
def fetch_stock_ohlcv(symbol, timeframe, limit=100):
    """Fetches historical stock data and formats it to match the crypto layout."""
    # yfinance uses slightly different timeframe labels, so we map them
    interval_map = {"1m": "1m", "5m": "5m", "15m": "15m", "1h": "1h"}
    if timeframe not in interval_map:
        print(f"Timeframe {timeframe} not supported for stocks.")
        return None

    # yfinance requires a 'period' to look back. 7 days is enough for small limits.
    period = "7d" if timeframe in ["1m", "5m", "15m"] else "1mo"

    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval_map[timeframe])

        if df.empty:
            return None

        # Reset the index so the Date/Time becomes a standard column
        df = df.reset_index()
        
        # Determine the name of the time column (it varies in yfinance)
        time_col = 'Datetime' if 'Datetime' in df.columns else 'Date'
        
        # Rename columns to strictly match our crypto formatting (lowercase)
        df = df.rename(columns={
            time_col: 'timestamp',
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume'
        })

        # Keep only the columns we need, dropping dividends/stock splits
        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        
        # Remove timezone data so it matches the crypto timestamps perfectly
        df['timestamp'] = df['timestamp'].dt.tz_localize(None)

        # Return the requested number of rows
        return df.tail(limit).reset_index(drop=True)
    
    except Exception as e:
        print(f"Error fetching stock data for {symbol}: {e}")
        return None


if __name__ == "__main__":
    print("Initializing Market Clients...")
    client = get_binance_client()
    
    # 1. Test Crypto
    crypto_symbol = "BTC/USDT"
    print(f"\n--- Testing Crypto Data: {crypto_symbol} (15m) ---")
    crypto_df = fetch_crypto_ohlcv(client, crypto_symbol, "15m", limit=3)
    print(crypto_df)
    
    # 2. Test Indian Stocks (NSE requires the .NS suffix)
    stock_symbol = "RELIANCE.NS" 
    print(f"\n--- Testing Indian Stock Data: {stock_symbol} (15m) ---")
    stock_df = fetch_stock_ohlcv(stock_symbol, "15m", limit=3)
    print(stock_df)