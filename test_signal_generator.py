import MetaTrader5 as mt5
import pandas as pd
from signal_generator import get_candles, calculate_moving_averages, generate_signal

# -----------------------------
# STEP 1: Initialize MT5
# -----------------------------
if not mt5.initialize():
    print("MT5 initialization failed")
    mt5.shutdown()
    exit()

symbol = "EURUSD"  # Symbol to test
timeframe = mt5.TIMEFRAME_H1  # 1-hour candles
num_candles = 100  # Number of candles to fetch

# -----------------------------
# STEP 2: Fetch Data
# -----------------------------
df = get_candles(symbol, timeframe, num_candles)
print("Last 5 rows of candle data:")
print(df.tail())

# -----------------------------
# STEP 3: Calculate Indicators
# -----------------------------
df = calculate_moving_averages(df, short=10, long=50)
print("Last 5 rows with moving averages:")
print(df[['close', 'MA_short', 'MA_long']].tail())

# -----------------------------
# STEP 4: Generate Signal
# -----------------------------
signal = generate_signal(df)
print(f"Trading signal: {signal}")

# -----------------------------
# STEP 5: Shutdown MT5
# -----------------------------
mt5.shutdown()
