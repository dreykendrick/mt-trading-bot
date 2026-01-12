"""
MetaTrader5 Trade Executor Module
Enhanced version with comprehensive fixes for MT5 errors 10030 and 10027
Implements dynamic filling mode detection and community-recommended solutions
"""

import MetaTrader5 as mt5
import logging
import time
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_filling_mode(symbol):
    """
    Dynamically query the symbol's allowed filling mode
    This is CRITICAL for avoiding error 10030
    
    MT5 Filling Modes:
    - ORDER_FILLING_FOK (Fill or Kill): Execute entire volume or reject
    - ORDER_FILLING_IOC (Immediate or Cancel): Execute available volume, cancel rest
    - ORDER_FILLING_RETURN: Can execute in multiple deals
    
    Args:
        symbol (str): Trading symbol
        
    Returns:
        int: Allowed filling mode for the symbol
    """
    # Get symbol info
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        logger.error(f"Failed to get symbol info for {symbol}")
        return mt5.ORDER_FILLING_RETURN  # Safe fallback
    
    # Get filling mode from symbol properties
    filling_mode = symbol_info.filling_mode
    
    # Map filling mode to MT5 constants
    # filling_mode is a bit mask that can contain multiple modes
    if filling_mode & 1:  # ORDER_FILLING_FOK
        filling_type = mt5.ORDER_FILLING_FOK
        filling_name = "FOK (Fill or Kill)"
    elif filling_mode & 2:  # ORDER_FILLING_IOC
        filling_type = mt5.ORDER_FILLING_IOC
        filling_name = "IOC (Immediate or Cancel)"
    else:  # Default to RETURN
        filling_type = mt5.ORDER_FILLING_RETURN
        filling_name = "RETURN"
    
    logger.info(f"Symbol {symbol} allows filling mode: {filling_name} (value: {filling_mode})")
    
    # Special handling for specific symbols (e.g., Gold/XAUUSD often requires RETURN)
    if "XAU" in symbol.upper() or "GOLD" in symbol.upper():
        logger.info(f"Gold symbol detected - forcing ORDER_FILLING_RETURN for safety")
        return mt5.ORDER_FILLING_RETURN
    
    return filling_type


def validate_lot_size(symbol, lot_size):
    """
    Validate and normalize lot size according to broker requirements
    
    Args:
        symbol (str): Trading symbol
        lot_size (float): Requested lot size
        
    Returns:
        float: Validated and normalized lot size, or None if invalid
    """
    symbol_info = mt5.symbol_info(symbol)
    
    if symbol_info is None:
        logger.error(f"Failed to get symbol info for {symbol}")
        return None
    
    # Get volume constraints
    volume_min = symbol_info.volume_min
    volume_max = symbol_info.volume_max
    volume_step = symbol_info.volume_step
    
    logger.info(f"Volume constraints - Min: {volume_min}, Max: {volume_max}, Step: {volume_step}")
    
    # Validate lot size is within bounds
    if lot_size < volume_min:
        logger.warning(f"Lot size {lot_size} below minimum {volume_min}, adjusting to minimum")
        lot_size = volume_min
    elif lot_size > volume_max:
        logger.warning(f"Lot size {lot_size} above maximum {volume_max}, adjusting to maximum")
        lot_size = volume_max
    
    # Round to nearest volume step
    lot_size = round(lot_size / volume_step) * volume_step
    
    # Round to appropriate decimal places based on volume_step
    if volume_step >= 1.0:
        lot_size = round(lot_size, 0)
    elif volume_step >= 0.1:
        lot_size = round(lot_size, 1)
    else:
        lot_size = round(lot_size, 2)
    
    logger.info(f"Validated lot size: {lot_size}")
    return lot_size


def normalize_price(symbol, price):
    """
    Normalize price to symbol's digit precision
    Critical for avoiding invalid price errors
    
    Args:
        symbol (str): Trading symbol
        price (float): Price to normalize
        
    Returns:
        float: Normalized price
    """
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        return price
    
    # Round to symbol's digits
    normalized = round(price, symbol_info.digits)
    return normalized


def get_symbol_pip_value(symbol):
    """
    Get the pip value (point value) for a symbol
    Handles different digit formats (3/5 digits vs 2/4 digits)
    
    Args:
        symbol (str): Trading symbol
        
    Returns:
        float: Pip value
    """
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        return 0.0001  # Default fallback
    
    point = symbol_info.point
    
    # For 5-digit and 3-digit brokers, a pip is 10 points
    if symbol_info.digits == 5 or symbol_info.digits == 3:
        pip_value = point * 10
    else:
        pip_value = point
    
    return pip_value


def calculate_stop_loss_price(symbol, trade_type, entry_price, stop_loss_pips, safety_buffer_pips=5):
    """
    Calculate stop loss price with safety buffer and broker compliance
    Uses entry price instead of current market price for accuracy
    
    Args:
        symbol (str): Trading symbol
        trade_type (str): 'BUY' or 'SELL'
        entry_price (float): Actual entry price of the order
        stop_loss_pips (float): Stop loss distance in pips
        safety_buffer_pips (float): Additional buffer to avoid broker rejection
        
    Returns:
        float: Stop loss price, or None if calculation fails
    """
    # Get symbol info
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        logger.error(f"Failed to get symbol info for {symbol}")
        return None
    
    # Get pip value
    pip_value = get_symbol_pip_value(symbol)
    
    # Get minimum stop level (broker requirement)
    stops_level = symbol_info.trade_stops_level
    min_stop_distance = stops_level * symbol_info.point
    
    logger.info(f"Broker minimum stop level: {stops_level} points ({min_stop_distance:.5f})")
    
    # Calculate total distance including safety buffer
    total_pips = stop_loss_pips + safety_buffer_pips
    stop_distance = total_pips * pip_value
    
    # Ensure stop distance meets broker minimum
    if stop_distance < min_stop_distance:
        logger.warning(f"Calculated stop distance {stop_distance:.5f} below broker minimum {min_stop_distance:.5f}")
        stop_distance = min_stop_distance * 1.5  # Add 50% buffer
        logger.info(f"Adjusted stop distance to {stop_distance:.5f}")
    
    # Calculate stop loss price based on trade type and ENTRY price
    if trade_type.upper() == 'BUY':
        sl_price = entry_price - stop_distance
        logger.info(f"BUY SL calculation - Entry: {entry_price}, SL: {sl_price} ({total_pips} pips below)")
    elif trade_type.upper() == 'SELL':
        sl_price = entry_price + stop_distance
        logger.info(f"SELL SL calculation - Entry: {entry_price}, SL: {sl_price} ({total_pips} pips above)")
    else:
        logger.error(f"Invalid trade type: {trade_type}")
        return None
    
    # Normalize to symbol digits
    sl_price = normalize_price(symbol, sl_price)
    
    return sl_price


def place_market_order(symbol, trade_type, lot_size, deviation=20):
    """
    Place market order with dynamically detected filling mode
    This is the KEY fix for error 10030
    
    Args:
        symbol (str): Trading symbol
        trade_type (str): 'BUY' or 'SELL'
        lot_size (float): Position size in lots
        deviation (int): Maximum price deviation in points (default: 20)
        
    Returns:
        dict: Order result with ticket number and entry price, or None if failed
    """
    # Validate lot size
    validated_lot = validate_lot_size(symbol, lot_size)
    if validated_lot is None:
        return None
    
    # Get current tick data with retry logic
    max_retries = 3
    tick = None
    for attempt in range(max_retries):
        tick = mt5.symbol_info_tick(symbol)
        if tick is not None:
            break
        logger.warning(f"Failed to get tick data, retry {attempt + 1}/{max_retries}")
        time.sleep(0.5)
    
    if tick is None:
        logger.error(f"Failed to get tick data for {symbol} after {max_retries} attempts")
        return None
    
    # Get symbol info
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        logger.error(f"Failed to get symbol info for {symbol}")
        return None
    
    # CRITICAL: Get the allowed filling mode dynamically
    filling_mode = get_filling_mode(symbol)
    
    # Calculate spread for logging
    spread = (tick.ask - tick.bid) / symbol_info.point
    
    # Determine order type and price
    if trade_type.upper() == 'BUY':
        order_type = mt5.ORDER_TYPE_BUY
        price = tick.ask
        price_name = "ASK"
    elif trade_type.upper() == 'SELL':
        order_type = mt5.ORDER_TYPE_SELL
        price = tick.bid
        price_name = "BID"
    else:
        logger.error(f"Invalid trade type: {trade_type}")
        return None
    
    # Normalize price
    price = normalize_price(symbol, price)
    
    # Log pre-trade details
    logger.info(f"=" * 70)
    logger.info(f"STEP 1: PLACING MARKET ORDER")
    logger.info(f"=" * 70)
    logger.info(f"Symbol: {symbol}")
    logger.info(f"Trade Type: {trade_type}")
    logger.info(f"Lot Size: {validated_lot}")
    logger.info(f"Entry Price ({price_name}): {price}")
    logger.info(f"Bid: {tick.bid} | Ask: {tick.ask}")
    logger.info(f"Spread: {spread:.1f} points")
    logger.info(f"Deviation: {deviation} points")
    logger.info(f"Filling Mode: {filling_mode}")
    logger.info(f"=" * 70)
    
    # Prepare order request with DYNAMIC filling mode
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": validated_lot,
        "type": order_type,
        "price": price,
        "deviation": deviation,
        "magic": 234000,
        "comment": "MT5 Bot v2.0",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": filling_mode,  # DYNAMIC - NOT HARDCODED!
    }
    
    # Send order with retry logic
    max_order_retries = 2
    result = None
    
    for attempt in range(max_order_retries):
        result = mt5.order_send(request)
        
        if result is None:
            logger.error(f"Order send failed - No result returned (attempt {attempt + 1}/{max_order_retries})")
            time.sleep(1)
            continue
        
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            break
        
        # Handle specific error codes
        if result.retcode == 10030:
            logger.error(f"Error 10030: Invalid trade parameters")
            logger.error(f"Retcode: {result.retcode}, Comment: {result.comment}")
            logger.error(f"This might be a filling mode issue - current mode: {filling_mode}")
        elif result.retcode == 10027:
            logger.error(f"Error 10027: Invalid stops")
        else:
            logger.error(f"Order failed - Retcode: {result.retcode}, Comment: {result.comment}")
        
        time.sleep(1)
    
    # Check final result
    if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
        logger.error("✗ Market order placement failed")
        return None
    
    logger.info(f"✓ Market order placed successfully!")
    logger.info(f"Ticket: {result.order}")
    logger.info(f"Volume: {result.volume}")
    logger.info(f"Entry Price: {result.price}")
    
    return {
        'ticket': result.order,
        'entry_price': result.price,
        'volume': result.volume
    }


def modify_order_add_stop_loss(ticket, symbol, trade_type, entry_price, stop_loss_pips):
    """
    Modify existing order to add stop loss
    Uses actual entry price for accurate SL calculation
    
    Args:
        ticket (int): Order ticket number
        symbol (str): Trading symbol
        trade_type (str): 'BUY' or 'SELL'
        entry_price (float): Actual entry price from filled order
        stop_loss_pips (float): Stop loss distance in pips
        
    Returns:
        bool: True if modification successful, False otherwise
    """
    # Calculate stop loss price using ENTRY price
    sl_price = calculate_stop_loss_price(symbol, trade_type, entry_price, stop_loss_pips)
    if sl_price is None:
        logger.error("Failed to calculate stop loss price")
        return False
    
    # Wait a moment for position to register
    time.sleep(0.5)
    
    # Get position info
    position = mt5.positions_get(ticket=ticket)
    if position is None or len(position) == 0:
        logger.error(f"Position with ticket {ticket} not found")
        return False
    
    position = position[0]
    
    logger.info(f"=" * 70)
    logger.info(f"STEP 2: ADDING STOP LOSS")
    logger.info(f"=" * 70)
    logger.info(f"Ticket: {ticket}")
    logger.info(f"Symbol: {symbol}")
    logger.info(f"Trade Type: {trade_type}")
    logger.info(f"Entry Price: {entry_price}")
    logger.info(f"Stop Loss: {sl_price} ({stop_loss_pips} pips)")
    logger.info(f"=" * 70)
    
    # Prepare modification request
    request = {
        "action": mt5.TRADE_ACTION_SLTP,
        "symbol": symbol,
        "position": ticket,
        "sl": sl_price,
        "tp": 0.0,
    }
    
    # Send modification request with retry
    max_retries = 3
    result = None
    
    for attempt in range(max_retries):
        result = mt5.order_send(request)
        
        if result is None:
            logger.error(f"Modification failed - No result (attempt {attempt + 1}/{max_retries})")
            time.sleep(1)
            continue
        
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            break
        
        logger.error(f"Modification failed - Retcode: {result.retcode}, Comment: {result.comment}")
        time.sleep(1)
    
    if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
        logger.error("✗ Stop loss modification failed")
        return False
    
    logger.info(f"✓ Stop loss added successfully!")
    logger.info(f"Stop Loss Price: {sl_price}")
    
    return True


def execute_trade(symbol, trade_type, lot_size, stop_loss_pips=50, deviation=20):
    """
    Execute complete trade with two-step process and dynamic filling mode detection
    
    Args:
        symbol (str): Trading symbol (e.g., 'EURUSD', 'XAUUSD')
        trade_type (str): 'BUY' or 'SELL'
        lot_size (float): Position size in lots
        stop_loss_pips (float): Stop loss distance in pips (default: 50)
        deviation (int): Maximum price deviation in points (default: 20)
        
    Returns:
        bool: True if trade executed successfully with stop loss, False otherwise
    """
    logger.info(f"\n{'=' * 70}")
    logger.info(f"INITIATING TWO-STEP TRADE EXECUTION")
    logger.info(f"Timestamp: {datetime.now()}")
    logger.info(f"{'=' * 70}\n")
    
    # Step 1: Place market order with dynamic filling mode
    order_result = place_market_order(symbol, trade_type, lot_size, deviation)
    
    if order_result is None:
        logger.error("✗ Trade execution failed at Step 1 (Market Order)")
        return False
    
    ticket = order_result['ticket']
    entry_price = order_result['entry_price']
    
    # Step 2: Add stop loss using actual entry price
    sl_success = modify_order_add_stop_loss(ticket, symbol, trade_type, entry_price, stop_loss_pips)
    
    if not sl_success:
        logger.warning(f"⚠ Trade opened but stop loss modification failed for ticket {ticket}")
        logger.warning("Position is open WITHOUT stop loss protection!")
        return False
    
    logger.info(f"\n{'=' * 70}")
    logger.info(f"✓✓ TRADE EXECUTION COMPLETE ✓✓")
    logger.info(f"Ticket: {ticket}")
    logger.info(f"Symbol: {symbol}")
    logger.info(f"Type: {trade_type}")
    logger.info(f"Lot Size: {lot_size}")
    logger.info(f"Entry Price: {entry_price}")
    logger.info(f"Stop Loss: {stop_loss_pips} pips")
    logger.info(f"{'=' * 70}\n")
    
    return True