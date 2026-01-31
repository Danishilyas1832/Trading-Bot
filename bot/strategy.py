import ccxt
import pandas as pd
import time
from ta.momentum import RSIIndicator
from bot.notify import notify_user

exchange = ccxt.binance({
    "enableRateLimit": True,
    "timeout": 20000,
})

TIMEFRAMES = {
    "1h": 200,
    "30m": 200,
    "15m": 200
}


# -------------------------
# FETCH OHLCV
# -------------------------
def fetch_data(symbol, timeframe):
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=TIMEFRAMES[timeframe])
    df = pd.DataFrame(
        ohlcv,
        columns=["time", "open", "high", "low", "close", "volume"]
    )
    return df


# -------------------------
# SUPPORT & RESISTANCE
# -------------------------
def support_resistance(df):
    support = df["low"].rolling(20).min().iloc[-1]
    resistance = df["high"].rolling(20).max().iloc[-1]
    return support, resistance


# -------------------------
# RSI CHECK
# -------------------------
def rsi_favorable(df, direction):
    rsi = RSIIndicator(df["close"], window=14).rsi().iloc[-1]

    if direction == "bullish":
        return 30 < rsi < 60
    else:
        return 40 < rsi < 70


# -------------------------
# RETEST LOGIC
# -------------------------
def is_retest(price, level, tolerance=0.004):
    return abs(price - level) / level <= tolerance

def trend_direction(df):
    ema200 = df["close"].ewm(span=200).mean().iloc[-1]
    price = df["close"].iloc[-1]

    if price > ema200:
        return "bullish"
    else:
        return "bearish"

# -------------------------
# FIBONACCI (1H ONLY)
# -------------------------
def fibonacci_levels(df, direction):
    high = df["high"].tail(50).max()
    low = df["low"].tail(50).min()

    if direction == "bullish":
        return {
            "0.5": high - (high - low) * 0.5,
            "0.618": high - (high - low) * 0.618,
            "0.65": high - (high - low) * 0.65
        }
    else:
        return {
            "0.5": low + (high - low) * 0.5,
            "0.618": low + (high - low) * 0.618,
            "0.65": low + (high - low) * 0.65
        }



def in_golden_pocket(price, fib):
    return fib["0.618"] <= price <= fib["0.65"] or abs(price - fib["0.5"]) / price < 0.002


# -------------------------
# MAIN STRATEGY
# -------------------------
def analyze_coin(symbol):
    try:
        df_1h = fetch_data(symbol, "1h")
        df_30m = fetch_data(symbol, "30m")
        df_15m = fetch_data(symbol, "15m")

        price = df_15m["close"].iloc[-1]

        direction = trend_direction(df_1h)

        # Support & Resistance
        s1, r1 = support_resistance(df_1h)

        # RSI
        if not (
            rsi_favorable(df_1h, direction)
            and rsi_favorable(df_30m, direction)
            and rsi_favorable(df_15m, direction)
        ):
            return None

        # Retest
        if direction == "bullish" and not is_retest(price, s1):
            return None

        if direction == "bearish" and not is_retest(price, r1):
            return None

        # Fibonacci
        fib = fibonacci_levels(df_1h, direction)
        if not in_golden_pocket(price, fib):
            return None

        return {
            "symbol": symbol,
            "side": "BUY" if direction == "bullish" else "SELL",
            "price": price
        }

    except Exception as e:
        print("Error:", e)
        return None


# -------------------------
# BOT LOOP
# -------------------------
def run_bot(coins):
    print("🤖 Bot started")

    while True:
        for symbol in coins:
            signal = analyze_coin(symbol)

            if signal:
                notify_user(
                    f"{signal['side']} SIGNAL: {symbol}",
                    f"""
Side: {signal['side']}
Entry: {signal['price']}
Timeframe: 1H / 30M / 15M
Golden Pocket Confirmed
Risk Reward: 1:2
"""
                )
                time.sleep(300)  # prevent spam per coin

        time.sleep(60)  # re-scan market every 1 minute
