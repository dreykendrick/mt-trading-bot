"""
Execution module for MT5 trading bot v2.0
Contains trade execution with dynamic filling mode detection
Implements community-recommended solutions for MT5 error 10030
"""

from .trade_executor import (
    execute_trade,
    get_filling_mode,
    validate_lot_size,
    normalize_price,
    get_symbol_pip_value,
    calculate_stop_loss_price,
    place_market_order,
    modify_order_add_stop_loss
)

__all__ = [
    'execute_trade',
    'get_filling_mode',
    'validate_lot_size',
    'normalize_price',
    'get_symbol_pip_value',
    'calculate_stop_loss_price',
    'place_market_order',
    'modify_order_add_stop_loss'
]