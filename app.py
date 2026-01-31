import json
import sqlite3
from bot.notify import notify_user  # assuming your code above is in notifications.py
from flask import request
from threading import Thread
from bot.strategy import run_bot
from flask import Flask
from flask_socketio import SocketIO
from binance.client import Client
from binance import ThreadedWebsocketManager
import requests


app = Flask(__name__)
app.secret_key = "supersecret"
socketio = SocketIO(app, cors_allowed_origins="*")
client = Client()  # public data only
twm = ThreadedWebsocketManager()
twm.start()  # start once globally

ALL_COINS = [
    "BTCUSDT","ETHUSDT","BNBUSDT","SOLUSDT","XRPUSDT",
    "ADAUSDT","AVAXUSDT","DOGEUSDT","DOTUSDT","MATICUSDT"
]

user_selected_coins = {}
@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        try:
            c.execute(
                "INSERT INTO users (username,password) VALUES (?,?)",
                (username,password)
            )
            conn.commit()
            session["user"] = username   # auto login
            return redirect("/dashboard")

        except sqlite3.IntegrityError:
            return "Username already exists"

        finally:
            conn.close()

    return render_template("signup.html")

from flask import Flask, render_template, session, redirect, jsonify
from flask_socketio import SocketIO, emit
from binance.client import Client
from binance import ThreadedWebsocketManager
import sqlite3, json, threading

app = Flask(__name__)
app.secret_key = "supersecret"
socketio = SocketIO(app, cors_allowed_origins="*")
client = Client()  # Binance public data only

# In-memory selected coins
user_selected_coins = {}

# API for historical candles
@app.route("/api/candles/<symbol>/<interval>")
def candles(symbol, interval):
    klines = client.get_klines(symbol=symbol.upper(), interval=interval, limit=500)
    data = [{
        "time": int(k[0]/1000),
        "open": float(k[1]),
        "high": float(k[2]),
        "low": float(k[3]),
        "close": float(k[4])
    } for k in klines]
    return jsonify(data)
@app.route("/api/fib/<symbol>")
def fib_levels(symbol):
    klines = client.get_klines(
        symbol=symbol.upper(),
        interval="1h",
        limit=100
    )

    highs = [float(k[2]) for k in klines]
    lows = [float(k[3]) for k in klines]

    high = max(highs)
    low = min(lows)

    fib_05 = high - (high - low) * 0.5
    fib_618 = high - (high - low) * 0.618
    fib_65 = high - (high - low) * 0.65

    return jsonify({
        "high": high,
        "low": low,
        "fib_05": fib_05,
        "fib_618": fib_618,
        "fib_65": fib_65
    })
# SocketIO for live candles
def start_socket(symbol, interval, sid):
    twm = ThreadedWebsocketManager()
    twm.start()
    def handle(msg):
        if msg["e"] != "kline":
            return
        k = msg["k"]
        candle = {
            "time": int(k["t"]/1000),
            "open": float(k["o"]),
            "high": float(k["h"]),
            "low": float(k["l"]),
            "close": float(k["c"])
        }
        socketio.emit("candle", candle, room=sid)
    twm.start_kline_socket(symbol=symbol.lower(), interval=interval, callback=handle)

@app.route("/subscribe/<symbol>/<interval>")
def subscribe(symbol, interval):
    def handle(msg):
        if msg["e"] != "kline": return
        k = msg["k"]
        candle = {
            "time": int(k["t"]/1000),
            "open": float(k["o"]),
            "high": float(k["h"]),
            "low": float(k["l"]),
            "close": float(k["c"])
        }
        socketio.emit("candle", candle)

    # Start kline socket for this symbol
    twm.start_kline_socket(symbol=symbol.lower(), interval=interval, callback=handle)
    return {"status":"subscribed"}
@app.route("/api/latest_price/<symbol>")
def latest_price(symbol):
    symbol = symbol.upper()
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    resp = requests.get(url).json()
    return jsonify({"price": float(resp["price"])})
@app.route("/selected")
def selected_page():
    if "user" not in session:
        return redirect("/")
    username = session["user"]
    coins = user_selected_coins.get(username)
    if not coins:
        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT coins FROM users WHERE username=?", (username,))
        row = c.fetchone()
        conn.close()
        if row and row[0]:
            coins = json.loads(row[0])
        else:
            coins = []
    return render_template("selected.html", selected=coins)


@app.route("/", methods=["GET", "POST"])
def login():
    # If user is already logged in, go to dashboard
    if "user" in session:
        return redirect("/dashboard")

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        # Check user in database
        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user"] = username
            user_selected_coins[username] = []
            return redirect("/dashboard")
        else:
            return "Invalid username or password"

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    username = session["user"]

    import json
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT coins FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()

    if row and row[0]:
        selected_coins = json.loads(row[0])
    else:
        selected_coins = []

    # Keep in-memory dictionary updated
    user_selected_coins[username] = selected_coins

    return render_template(
        "dashboard.html",
        coins=ALL_COINS,
        selected=selected_coins
    )




@app.route("/select-coins", methods=["POST"])
def select_coins():
    data = request.json
    coins = data["coins"]

    if 5 <= len(coins) <= 10:
        username = session["user"]
        user_selected_coins[username] = coins

        # Save to database
        import json
        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("UPDATE users SET coins=? WHERE username=?", (json.dumps(coins), username))
        conn.commit()
        conn.close()

        # Trigger notifications
        title = f"{username} selected coins"
        message = "Selected coins: " + ", ".join(coins)
        notify_user(title, message)

        return {"status": "ok"}

    return {"error": "Select 5–10 coins"}


@app.route("/start-bot")
def start_bot():
    if "user" not in session:
        return {"error": "User not logged in"}, 401

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT coins FROM users WHERE username=?", (session["user"],))
    row = c.fetchone()
    conn.close()

    if row and row[0]:
        coins = json.loads(row[0])
    else:
        return {"error": "No coins selected"}

    # Start the bot in a separate thread
    Thread(target=run_bot, args=(coins,), daemon=True).start()
    return {"status": "bot started"}

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    socketio.run(app, debug=True)
