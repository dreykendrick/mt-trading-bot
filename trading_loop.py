# trading_loop.py
# This script runs your MT5 trading bot continuously, executing trades
# only when your strategy allows, one trade at a time.

import time
from execution.trade_executor import execute_trade
from strategy.signal_generator import get_trade_signal
from utils.mt5_utils import initialize_mt5, has_open_position

# ==========================
# CONFIGURATION
# ==========================
SYMBOL = "EURUSD"           # The currency pair you want to trade
CHECK_INTERVAL = 5           # How often (in seconds) the bot checks the market
RISK_PERCENT = 1.0           # Risk per trade (% of account balance)
STOP_LOSS_PIPS = 50          # Stop loss for each trade in pips

# ==========================
# TRADING LOOP FUNCTION
# ==========================
def trading_loop():
    """
    Main loop that runs the trading bot continuously.
    """
    print("Initializing MT5 connection...")
    initialize_mt5()  # Connect to MetaTrader 5

    print("Bot is running. Press Ctrl+C to stop.")
    
    while True:
        try:
            # 1️⃣ Check if we already have an open trade
            if has_open_position(SYMBOL):
                print("Trade already open. Standing by...")
                time.sleep(CHECK_INTERVAL)
                continue  # Skip to next loop iteration

            # 2️⃣ Ask the strategy if we should trade
            signal = get_trade_signal(SYMBOL)  # 'BUY', 'SELL', or None
            if signal is None:
                print("No trade signal. Standing by...")
                time.sleep(CHECK_INTERVAL)
                continue  # Skip to next loop iteration

            # 3️⃣ Execute trade if strategy gives a signal
            print(f"Signal detected: {signal}. Executing trade...")
            trade_success = execute_trade(
                symbol=SYMBOL,
                trade_type=signal,
                risk_percent=RISK_PERCENT,
                stop_loss_pips=STOP_LOSS_PIPS
            )

            if trade_success:
                print(f"Trade executed successfully: {signal}")
            else:
                print("Trade failed. Will retry later.")

            # 4️⃣ Wait before checking again
            time.sleep(CHECK_INTERVAL)

        except Exception as e:
            print(f"Unexpected error: {e}. Retrying in {CHECK_INTERVAL}s...")
            time.sleep(CHECK_INTERVAL)


# ==========================
# START THE BOT
# ==========================
if __name__ == "__main__":
    trading_loop()
