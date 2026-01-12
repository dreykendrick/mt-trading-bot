def calculate_position_size(
    account_balance,
    risk_percent,
    stop_loss_pips,
    pip_value_per_lot
):
    """
    Calculate safe position size.

    account_balance: total account money
    risk_percent: % risk per trade (e.g. 0.5)
    stop_loss_pips: distance to stop loss
    pip_value_per_lot: value of 1 pip for 1 lot
    """

    risk_amount = account_balance * (risk_percent / 100)

    position_size = risk_amount / (stop_loss_pips * pip_value_per_lot)

    return round(position_size, 2)
