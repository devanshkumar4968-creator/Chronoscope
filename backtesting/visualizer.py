import pandas as pd
import plotly.graph_objects as go
from backtest_runner import run_backtest
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.cache_manager import load_from_cache

def plot_trades(symbol, timeframe):
    print(f"Generating chart for {symbol}...")
    
    # Load the raw data
    df = load_from_cache(symbol, timeframe)
    if df is None: return

    # Run the backtest to get our list of trades
    wins, losses = run_backtest(symbol, timeframe)
    all_trades = wins + losses

    # Create the candlestick chart
    fig = go.Figure(data=[go.Candlestick(
        x=df['timestamp'],
        open=df['open'], high=df['high'],
        low=df['low'], close=df['close'],
        name="Price Action"
    )])

    # Plot the Winning Trades (Green Triangles)
    if wins:
        win_times = [t['entry_time'] for t in wins]
        win_prices = [t['entry_price'] for t in wins]
        fig.add_trace(go.Scatter(
            x=win_times, y=win_prices,
            mode='markers',
            marker=dict(symbol='triangle-up', size=15, color='rgba(0, 255, 0, 0.8)', line=dict(width=2, color='DarkSlateGrey')),
            name='Winning Entry'
        ))

    # Plot the Losing Trades (Red Triangles)
    if losses:
        loss_times = [t['entry_time'] for t in losses]
        loss_prices = [t['entry_price'] for t in losses]
        fig.add_trace(go.Scatter(
            x=loss_times, y=loss_prices,
            mode='markers',
            marker=dict(symbol='triangle-down', size=15, color='rgba(255, 0, 0, 0.8)', line=dict(width=2, color='DarkSlateGrey')),
            name='Losing Entry'
        ))

    # Clean up the chart layout
    fig.update_layout(
        title=f"AI Trade Execution Map: {symbol} ({timeframe})",
        yaxis_title="Price",
        xaxis_title="Time",
        template="plotly_dark",
        xaxis_rangeslider_visible=False
    )

    # Open the chart in your browser
    fig.show()

if __name__ == "__main__":
    # Let's visualize how the bot traded Reliance
    plot_trades("RELIANCE.NS", "15m")