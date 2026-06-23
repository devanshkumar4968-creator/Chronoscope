import pandas as pd
import yfinance as yf
import time
import sys
import os

# Link to our main directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.cache_manager import save_to_cache
from data.data_fetcher import get_binance_client

def download_historical_crypto(client, symbol, timeframe, days=180):
    """Downloads massive amounts of historical crypto data using pagination."""
    print(f"Downloading {days} days of {symbol} history...")
    
    # Calculate the timestamp for X days ago
    since = client.milliseconds() - (days * 24 * 60 * 60 * 1000)
    all_data = []
    
    while since < client.milliseconds():
        try:
            # Fetch 1000 candles at a time (the maximum Binance allows per request)
            ohlcv = client.fetch_ohlcv(symbol, timeframe, since=since, limit=1000)
            if not ohlcv:
                break
                
            all_data.extend(ohlcv)
            
            # Update 'since' to the timestamp of the very last candle + 1 millisecond
            # This tells Binance to give us the NEXT 1000 candles on the next loop
            since = ohlcv[-1][0] + 1
            time.sleep(0.5) # Sleep for half a second so Binance doesn't ban us for spamming
            
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            break
            
    df = pd.DataFrame(all_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    
    # Remove any accidental duplicate rows
    df = df.drop_duplicates(subset=['timestamp'])
    
    save_to_cache(df, symbol, timeframe)
    return df

def download_historical_stock(symbol, timeframe):
    """
    Downloads historical stock data. 
    Note: Yahoo Finance limits free 15m intraday data to the last 60 days.
    """
    print(f"Downloading max historical data for {symbol}...")
    interval_map = {"1m": "1m", "5m": "5m", "15m": "15m", "1h": "1h"}
    
    # yfinance limits intraday data lookbacks
    period = "60d" if timeframe in ["5m", "15m"] else "max"
    
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval_map[timeframe])
        
        if df.empty:
            print(f"No data found for {symbol}.")
            return None
            
        df = df.reset_index()
        time_col = 'Datetime' if 'Datetime' in df.columns else 'Date'
        df = df.rename(columns={
            time_col: 'timestamp', 'Open': 'open', 'High': 'high', 
            'Low': 'low', 'Close': 'close', 'Volume': 'volume'
        })
        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        df['timestamp'] = df['timestamp'].dt.tz_localize(None)
        
        save_to_cache(df, symbol, timeframe)
        return df
        
    except Exception as e:
        print(f"Error fetching stock data for {symbol}: {e}")
        return None
if __name__ == "__main__":
    from config.asset_profiles import PROFILES
    
    client = get_binance_client()
    tf = "15m"
    
    print("🚀 Starting Massive Historical Bulk Download...\n")
    
    # Loop through our new portfolio and download the correct data type
    for symbol in PROFILES.keys():
        if ".NS" in symbol:
            # It's an Indian Stock
            download_historical_stock(symbol, tf)
        else:
            # It's a Crypto Coin
            download_historical_crypto(client, symbol, tf, days=365)
            
    print("\n✅ Bulk download complete! All data successfully saved to the cache.")