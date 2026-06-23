# 🕰️ Chronoscope: Pure Quantitative Backtesting Engine

Chronoscope is an institutional-grade, cross-market algorithmic backtesting framework. It is designed purely for quantitative research, allowing users to simulate complex, multi-factor trading strategies across Cryptocurrency markets and traditional Equities without the liability of live execution or server deployment.

Instead of relying on rigid, hard-coded take-profits, Chronoscope utilizes a dynamic probability engine, R-Multiple tracking, and ATR-based capital preservation logic to hunt for "fat-tail" momentum trends in historical data.

## ⚙️ Core Strategy Architecture
Chronoscope evaluates historical market data using a 15-minute timeframe. It dynamically switches between two distinct sub-strategies depending on the asset class being analyzed:

1. **The Crypto Engine (Institutional Order Blocks):** Scans historical swing structure to find aggressive displacement candles (Order Blocks). Executes trades based on EMA trend alignment and ADX momentum triggers.
2. **The Equities Engine (Dynamic Breakouts):** Maps historical swing highs and lows to build dynamic Support and Resistance zones, enforcing a strict "Safe Time" filter to ignore opening volatility.

## 🛡️ Dynamic Capital Preservation
* **Position Sizing:** Every simulated trade risks exactly 1R. The engine calculates precise historical quantities based on the distance to the Initial Stop Loss.
* **The Break-Even Lock:** When a trade reaches 1.0 ATR in profit, the engine aggressively moves the Stop Loss to the Entry Price.
* **Continuous ATR Trailing:** As the trend continues, the engine trails the Stop Loss by a wider 2.0 ATR margin, allowing the asset to "breathe" through choppy consolidations.

## 🚀 How to Run Your Own Backtests

**1. Installation**
Clone the repository and install the required data processing engines:

git clone [https://github.com/YourUsername/Chronoscope-Backtester.git](https://github.com/YourUsername/Chronoscope-Backtester.git)
cd Chronoscope-Backtester
pip install pandas yfinance ccxt ta

2. Configuration
You have complete control over the research portfolio. Open config/asset_profiles.py to add or remove any global asset you wish to backtest. Assign the ORDER_BLOCK strategy to Crypto and the BREAKOUT strategy to Equities.

# config/asset_profiles.py
PROFILES = {
    "BTC/USDT": {"strategy": "ORDER_BLOCK"},
    "ETH/USDT": {"strategy": "ORDER_BLOCK"},
    "RELIANCE.NS": {"strategy": "BREAKOUT"},
    "TSLA": {"strategy": "BREAKOUT"} 
}

3. Execute the Engine
Run the master backtest runner. The engine will automatically fetch historical data via public APIs (CCXT and Yahoo Finance—no API keys required), process the strategy, and print a final R-Multiple performance matrix to your terminal.

python backtesting/backtest_runner.py

