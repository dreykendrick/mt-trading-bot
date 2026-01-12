import MetaTrader5 as mt5
import pandas as pd

def get_candles(symbol, timeframe, number_of_candles):
    """
    Fetch candle data from MetaTrader 5.
    """

    rates = mt5.copy_rates_from_pos(
        symbol,
        timeframe,
        0,
        number_of_candles
    )

    if rates is None:
        print("Failed to retrieve market data")
        return None

    data = pd.DataFrame(rates)
    data['time'] = pd.to_datetime(data['time'], unit='s')

    return data
