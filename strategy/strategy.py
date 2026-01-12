def detect_trend(candles):
    """
    Determine market trend based on price movement.

    Returns:
    "UP"    -> bullish trend
    "DOWN"  -> bearish trend
    "NONE"  -> no clear trend
    """

    if candles is None or len(candles) < 20:
        return "NONE"

    closes = candles["close"]

    recent = closes.iloc[-5:]
    previous = closes.iloc[-10:-5]

    if recent.mean() > previous.mean():
        return "UP"

    if recent.mean() < previous.mean():
        return "DOWN"

    return "NONE"
