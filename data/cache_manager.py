import os
import pandas as pd

# Define where the cache folder is located dynamically
CACHE_DIR = os.path.join(os.path.dirname(__file__), 'cache')

def generate_filename(symbol, timeframe):
    """
    Creates a safe filename for the CSV. 
    Windows doesn't like slashes in filenames, so we change BTC/USDT to BTC_USDT.
    """
    safe_symbol = symbol.replace('/', '_').replace('.', '_')
    return os.path.join(CACHE_DIR, f"{safe_symbol}_{timeframe}.csv")

def save_to_cache(df, symbol, timeframe):
    """Saves a Pandas DataFrame to a CSV file."""
    if df is None or df.empty:
        print(f"No data to save for {symbol}.")
        return False
    
    filepath = generate_filename(symbol, timeframe)
    
    # We save the file. index=False prevents pandas from adding an extra column of row numbers.
    df.to_csv(filepath, index=False) 
    print(f"Saved {len(df)} rows to cache: {filepath}")
    return True

def load_from_cache(symbol, timeframe):
    """Loads data from a saved CSV file if it exists."""
    filepath = generate_filename(symbol, timeframe)
    
    if os.path.exists(filepath):
        # parse_dates ensures the timestamp column is treated as time, not just text
        df = pd.read_csv(filepath, parse_dates=['timestamp'])
        return df
    
    print(f"No cache found for {symbol} ({timeframe}).")
    return None

# ==========================================
# QUICK TEST
# ==========================================
if __name__ == "__main__":
    print("Testing Cache Manager...")
    
    # 1. Create a tiny dummy table of fake data
    dummy_data = {
        'timestamp': ['2026-05-21 12:00:00'], 
        'open': [100], 'high': [105], 'low': [99], 'close': [102], 'volume': [500]
    }
    test_df = pd.DataFrame(dummy_data)
    
    # 2. Test saving it
    symbol_name = "TEST/COIN"
    tf = "15m"
    save_to_cache(test_df, symbol_name, tf)
    
    # 3. Test loading it back
    loaded_df = load_from_cache(symbol_name, tf)
    print("\nSuccessfully loaded from cache:")
    print(loaded_df)