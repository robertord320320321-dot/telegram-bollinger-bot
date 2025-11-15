# Telegram Impulse Movement Alert Bot
# -----------------------------------
# Este bot monitorea velas usando la API de Binance y envía alertas a Telegram
# cuando detecta un movimiento impulsivo (porcentaje configurable).

import requests
import time
import math
from datetime import datetime

# ==========================
# CONFIGURACIÓN DEL USUARIO
# ==========================
TELEGRAM_TOKEN = "8256503533:AAEiNBBDMxhMXGDJfzFmagPo03FYmJm7NVs"  # Coloca aquí tu token del Bot
CHAT_ID = "765703514"       # Coloca aquí tu chat ID
SYMBOL = "BTCUSDT"                # Par a analizar
INTERVAL = "1m"                   # Intervalo de vela (1m, 5m, 15m, etc.)
IMPULSE_PERCENT = 0.5             # % mínimo para considerar un movimiento impulsivo
POLLING_SECONDS = 10              # Frecuencia de revisión

# =============================================
# FUNCIONES PARA BINANCE Y ENVÍO A TELEGRAM
# =============================================

def get_candle():
    url = f"https://api.binance.com/api/v3/klines?symbol={SYMBOL}&interval={INTERVAL}&limit=2"
    data = requests.get(url).json()
    return data[-1]  # Última vela cerrada


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    requests.post(url, data=payload)


# ==========================
# ======================================
# BOLLINGER BANDS IMPLEMENTATION
# ======================================

def get_candles(limit=20):
    url = f"https://api.binance.com/api/v3/klines?symbol={SYMBOL}&interval={INTERVAL}&limit={limit}"
    return requests.get(url).json()


def bollinger_bands(close_prices, period=20, std_factor=2):
    if len(close_prices) < period:
        return None, None, None
    sma = sum(close_prices[-period:]) / period
    variance = sum((p - sma) ** 2 for p in close_prices[-period:]) / period
    std_dev = math.sqrt(variance)
    upper = sma + std_factor * std_dev
    lower = sma - std_factor * std_dev
    return upper, sma, lower


# LOOP PRINCIPAL DEL BOT
# ==========================
print("Bot iniciado...")
send_telegram("🚀 Bot de impulsos iniciado y monitoreando...")

while True:
    try:
        candle = get_candle()

        open_price = float(candle[1])
        close_price = float(candle[4])

        change_percent = ((close_price - open_price) / open_price) * 100

        # Señal por Bandas de Bollinger
        candles = get_candles()
        close_prices = [float(c[4]) for c in candles]
        upper, mid, lower = bollinger_bands(close_prices)

        if upper and (close_price > upper or close_price < lower):
            direction = "Por ENCIMA de la banda superior" if close_price > upper else "Por DEBAJO de la banda inferior"
            msg = (
                f"📉 *Alerta de Bandas de Bollinger* 📈
"
                f"Símbolo: {SYMBOL}
"
                f"Dirección: {direction}
"
                f"Precio: {close_price}
"
                f"Upper: {upper:.2f} | Lower: {lower:.2f}
"
                f"Hora: {datetime.utcnow()} UTC"
            )
            send_telegram(msg)

        # ==================================================
# Funciones adicionales: Squeeze, Volumen y Multi-par
# ==================================================

def bollinger_bandwidth(upper, lower, mid):
    return (upper - lower) / mid if mid and mid != 0 else None


def is_squeeze(close_prices, period=20, std_factor=2, bandwidth_threshold=0.02):
    upper, mid, lower = bollinger_bands(close_prices, period, std_factor)
    if not upper:
        return False, None
    bw = bollinger_bandwidth(upper, lower, mid)
    return (bw is not None and bw < bandwidth_threshold), bw


def avg_volume(candles, period=20):
    vols = [float(c[5]) for c in candles[-period:]]
    return sum(vols) / len(vols) if vols else None


def is_volume_spike(candles, factor=2, period=20):
    if len(candles) < period + 1:
        return False, None, None
    recent_vol = float(candles[-1][5])
    avg_vol = avg_volume(candles, period)
    if not avg_vol:
        return False, recent_vol, avg_vol
    return (recent_vol >= avg_vol * factor), recent_vol, avg_vol


# ==================================
# CONFIGURACIÓN ADICIONAL (USUARIO)
# ==================================
# Obtener top 100 monedas por volumen desde Binance
# Se actualizará automáticamente cada ciclo
MULTI_SYMBOLS = []  # se llenará dinámicamente
BANDWIDTH_THRESHOLD = 0.025   # umbral para considerar squeeze
VOLUME_SPIKE_FACTOR = 2       # cuánto mayor que el promedio debe ser el volumen
IMPULSE_PERCENT = 0.6         # % para movimiento impulsivo
PERIOD = 20                   # periodo para Bollinger y volumen
POLLING_SECONDS = 15          # espera entre rondas de chequeo


# ==================================
# LOOP PRINCIPAL (Multi-par & filtros)
# ==================================
print("Bot (BB + Squeeze + Volumen + Multi-par) iniciado...")
send_telegram("🚀 Bot de Bandas de Bollinger + Squeeze + Volumen iniciado")

while True:
    try:
        for sym in MULTI_SYMBOLS:
            # actualizar lista de top 100 por volumen
        try:
            tickers = requests.get("https://api.binance.com/api/v3/ticker/24hr").json()
            sorted_by_volume = sorted(tickers, key=lambda x: float(x.get('quoteVolume', 0)), reverse=True)
            MULTI_SYMBOLS = [t['symbol'] for t in sorted_by_volume if t['symbol'].endswith('USDT')][:100]
        except:
            pass

        # obtener velas
            url = f"https://api.binance.com/api/v3/klines?symbol={sym}&interval={INTERVAL}&limit={PERIOD+5}"
            candles = requests.get(url).json()

            # precios y vela actual
            close_price = float(candles[-1][4])
            open_price = float(candles[-1][1])
            change_percent = ((close_price - open_price) / open_price) * 100

            # Bollinger
            close_prices = [float(c[4]) for c in candles]
            upper, mid, lower = bollinger_bands(close_prices, PERIOD)

            # Squeeze
            squeeze, bw = is_squeeze(close_prices, PERIOD, 2, BANDWIDTH_THRESHOLD)

            # Volumen
            vol_spike, recent_vol, avg_vol = is_volume_spike(candles, VOLUME_SPIKE_FACTOR, PERIOD)

            # Movimiento impulsivo
            impulsive = abs(change_percent) >= IMPULSE_PERCENT

            # Señales individuales
            bb_breakout = upper and (close_price > upper or close_price < lower)
            bb_rebound = mid and ((close_price < upper and close_price > mid) or (close_price > lower and close_price < mid))

            # Lógica combinada (opción 5: Bandas + impulsos)
            combined_signal = False
            reasons = []

            # 1) Breakout con volumen y movimiento
            if bb_breakout and vol_spike and impulsive:
                combined_signal = True
                reasons.append('Breakout + Volumen + Impulso')

            # 2) Squeeze detectado y luego breakout con volumen
            if squeeze and bb_breakout and vol_spike:
                combined_signal = True
                reasons.append('Squeeze → Breakout + Volumen')

            # 3) Señal simple por breakout (si el usuario quiere menos estricto)
            if bb_breakout and vol_spike and not combined_signal:
                # aún interesante, pero menos filtrado
                reasons.append('Breakout + Volumen (sin impulso)')
                combined_signal = True

            # Enviar alertas detalladas
            if combined_signal:
                direction = 'Alcista' if close_price > upper else 'Bajista' if close_price < lower else 'Neutral'
                msg = (
                    f"📢 *Alerta avanzada - {sym}*
"
                    f"Razones: {', '.join(reasons)}
"
                    f"Precio: {close_price}
"
                    f"Cambio vela: {change_percent:.2f}%
"
                    f"Upper: {upper:.2f} | Mid: {mid:.2f} | Lower: {lower:.2f}
"
                    f"Bandwidth: {bw:.5f} | Squeeze: {squeeze}
"
                    f"Vol reciente: {recent_vol} | Vol avg: {avg_vol:.2f} | Spike: {vol_spike}
"
                    f"Hora: {datetime.utcnow()} UTC"
                )
                send_telegram(msg)

            # Mensajes opcionales: squeeze solo (sin breakout) — útil para anticipar
            if squeeze and not bb_breakout:
                msg = (
                    f"⏳ *Squeeze detectado - {sym}*
"
                    f"Bandwidth: {bw:.5f} (threshold {BANDWIDTH_THRESHOLD})
"
                    f"Upper: {upper:.2f} | Lower: {lower:.2f}
"
                    f"Hora: {datetime.utcnow()} UTC"
                )
                send_telegram(msg)

            time.sleep(0.5)  # pequeño descanso entre pares

        time.sleep(POLLING_SECONDS)

    except Exception as e:
        print("Error en loop principal:", e)
        time.sleep(5)
        if abs(change_percent) >= IMPULSE_PERCENT:
            direction = "⬆️ Alcista" if change_percent > 0 else "⬇️ Bajista"

            msg = (
                f"🔥 *Movimiento Impulsivo Detectado* 🔥\n"
                f"Símbolo: {SYMBOL}\n"
                f"Dirección: {direction}\n"
                f"Cambio: {change_percent:.2f}%\n"
                f"Intervalo: {INTERVAL}\n"
                f"Hora: {datetime.utcnow()} UTC"
            )

            send_telegram(msg)

        time.sleep(POLLING_SECONDS)

    except Exception as e:
        print("Error:", e)
        time.sleep(5)
