import time
import MetaTrader5 as mt5
from execution.trade_executor import execute_trade, has_open_position, calculate_lot_size
from strategy.signal_generator import get_trade_signal
from utils.logger import logger

# =========================
# CONFIGURATION
# =========================
SYMBOL = "EURUSD"
RISK_PERCENT = 1.0  # percent of account per trade
STOP_LOSS_PIPS = 50
DEVIATION = 20
CHECK_INTERVAL = 5  # seconds between checks

# =========================
# INITIALIZE MT5
# =========================
if not mt5.initialize():
    logger.error(f"MT5 initialize() failed, error code: {mt5.last_error()}")
    quit()

account_info = mt5.account_info()
logger.info("======================================================================")
logger.info("MT5 TRADING BOT v2.1 - FULL TRADING LOOP")
logger.info(f"Account Balance: ${account_info.balance:.2f}")
logger.info(f"Equity: ${account_info.equity:.2f}")
logger.info(f"Leverage: 1:{account_info.leverage}")
logger.info(f"Account Currency: {account_info.currency}")
logger.info("======================================================================")

# =========================
# FULL TRADING LOOP
# =========================
try:
    while True:
        # 1️⃣ Check for existing open position
        if has_open_position(SYMBOL):
            logger.info("A trade is already open. Waiting for it to close...")
            time.sleep(CHECK_INTERVAL)
            continue  # skip this iteration

        # 2️⃣ Get trade signal from strategy
        signal = get_trade_signal(SYMBOL)
        if signal is None:
            logger.info("No trade signal. Bot standing by...")
            time.sleep(CHECK_INTERVAL)
            continue  # skip this iteration

        # 3️⃣ Calculate lot size dynamically
        lot_size = calculate_lot_size(
            symbol=SYMBOL,
            risk_percent=RISK_PERCENT,
            stop_loss_pips=STOP_LOSS_PIPS
        )

        logger.info(f"Trade signal received: {signal}, Lot Size: {lot_size}")

        # 4️⃣ Execute trade
        trade_success = execute_trade(
            symbol=SYMBOL,
            trade_type=signal,
            lot_size=lot_size,
            deviation=DEVIATION,
            stop_loss_pips=STOP_LOSS_PIPS
        )

        if trade_success:
            logger.info(f"Trade executed successfully: {signal}, Lot Size: {lot_size}")
        else:
            logger.warning("Trade execution failed. Will retry in next loop.")

        # 5️⃣ Wait before next check
        time.sleep(CHECK_INTERVAL)

except KeyboardInterrupt:
    logger.info("Bot stopped manually by user.")

finally:
    mt5.shutdown()
    logger.info("======================================================================")
    logger.info("MT5 connection closed. Bot terminated.")
    logger.info("======================================================================")
