"""Technical indicator computation using the `ta` library.

Given a pandas OHLCV DataFrame (columns: Open, High, Low, Close, Volume),
this module computes a standard set of indicators and returns a clean dict
summary ready to be embedded in the LLM context string.
"""
from __future__ import annotations

import logging
from typing import Any

import pandas as pd

log = logging.getLogger(__name__)


def _safe_float(series: pd.Series, idx: int = -1) -> float | None:
    try:
        val = series.iloc[idx]
        if pd.isna(val):
            return None
        return round(float(val), 4)
    except Exception:
        return None


def compute_indicators(df: pd.DataFrame) -> dict[str, Any]:
    """Return a dict of indicator values from the tail of a OHLCV DataFrame."""
    if df is None or df.empty or len(df) < 15:
        return {}
    try:
        import ta
    except ImportError:
        log.error("ta library not installed — run: pip install ta")
        return {}

    result: dict[str, Any] = {}

    close = df["Close"]
    high  = df["High"]
    low   = df["Low"]
    vol   = df["Volume"] if "Volume" in df.columns else None

    # --- RSI (14) ---
    try:
        rsi_series = ta.momentum.RSIIndicator(close=close, window=14).rsi()
        result["rsi"] = _safe_float(rsi_series)
        if result["rsi"] is not None:
            if result["rsi"] > 70:
                result["rsi_signal"] = "overbought"
            elif result["rsi"] < 30:
                result["rsi_signal"] = "oversold"
            else:
                result["rsi_signal"] = "neutral"
    except Exception as e:
        log.debug("RSI error: %s", e)

    # --- MACD (12, 26, 9) ---
    try:
        macd_ind  = ta.trend.MACD(close=close)
        macd_val  = _safe_float(macd_ind.macd())
        macd_sig  = _safe_float(macd_ind.macd_signal())
        macd_hist = _safe_float(macd_ind.macd_diff())
        result["macd"]             = macd_val
        result["macd_signal_line"] = macd_sig
        result["macd_histogram"]   = macd_hist
        # Detect crossover: compare last two histogram values
        hist_series = macd_ind.macd_diff().dropna()
        if len(hist_series) >= 2:
            prev_h = hist_series.iloc[-2]
            curr_h = hist_series.iloc[-1]
            if prev_h <= 0 and curr_h > 0:
                result["macd_cross"] = "bullish_crossover"
            elif prev_h >= 0 and curr_h < 0:
                result["macd_cross"] = "bearish_crossover"
            else:
                result["macd_cross"] = "bullish" if curr_h > 0 else "bearish"
    except Exception as e:
        log.debug("MACD error: %s", e)

    # --- Bollinger Bands (20, 2) ---
    try:
        bb       = ta.volatility.BollingerBands(close=close, window=20, window_dev=2)
        bb_upper = _safe_float(bb.bollinger_hband())
        bb_lower = _safe_float(bb.bollinger_lband())
        bb_mid   = _safe_float(bb.bollinger_mavg())
        current  = _safe_float(close)
        result["bb_upper"] = bb_upper
        result["bb_lower"] = bb_lower
        result["bb_mid"]   = bb_mid
        if current and bb_upper and bb_lower:
            band_width = bb_upper - bb_lower
            if band_width > 0:
                pos = (current - bb_lower) / band_width
                if pos > 0.9:
                    result["bb_position"] = "near_upper_band (potential resistance)"
                elif pos < 0.1:
                    result["bb_position"] = "near_lower_band (potential support)"
                else:
                    result["bb_position"] = "mid_band"
    except Exception as e:
        log.debug("Bollinger Bands error: %s", e)

    # --- EMA 20 & 50 ---
    try:
        ema20 = ta.trend.EMAIndicator(close=close, window=20).ema_indicator()
        ema50 = ta.trend.EMAIndicator(close=close, window=50).ema_indicator()
        result["ema20"] = _safe_float(ema20)
        result["ema50"] = _safe_float(ema50)
        current = _safe_float(close)
        if result["ema20"] and result["ema50"] and current:
            if result["ema20"] > result["ema50"]:
                result["ema_trend"] = "bullish (EMA20 above EMA50)"
            else:
                result["ema_trend"] = "bearish (EMA20 below EMA50)"
            if current > result["ema20"]:
                result["price_vs_ema20"] = "above EMA20 (bullish bias)"
            else:
                result["price_vs_ema20"] = "below EMA20 (bearish bias)"
    except Exception as e:
        log.debug("EMA error: %s", e)

    # --- Stochastic (14, 3) ---
    try:
        stoch = ta.momentum.StochasticOscillator(
            high=high, low=low, close=close, window=14, smooth_window=3
        )
        stoch_k = _safe_float(stoch.stoch())
        stoch_d = _safe_float(stoch.stoch_signal())
        result["stoch_k"] = stoch_k
        result["stoch_d"] = stoch_d
        if stoch_k is not None:
            if stoch_k > 80:
                result["stoch_signal"] = "overbought"
            elif stoch_k < 20:
                result["stoch_signal"] = "oversold"
            else:
                result["stoch_signal"] = "neutral"
    except Exception as e:
        log.debug("Stochastic error: %s", e)

    # --- ATR (14) — volatility ---
    try:
        atr = ta.volatility.AverageTrueRange(high=high, low=low, close=close, window=14)
        result["atr"] = _safe_float(atr.average_true_range())
    except Exception as e:
        log.debug("ATR error: %s", e)

    # --- Volume analysis ---
    if vol is not None:
        try:
            avg_vol = vol.rolling(20).mean().iloc[-1]
            curr_vol = vol.iloc[-1]
            result["volume_current"] = int(curr_vol)
            result["volume_avg20"] = int(avg_vol)
            if avg_vol > 0:
                vol_ratio = curr_vol / avg_vol
                result["volume_ratio"] = round(float(vol_ratio), 2)
                if vol_ratio > 1.5:
                    result["volume_signal"] = "high volume spike (strong move)"
                elif vol_ratio < 0.5:
                    result["volume_signal"] = "low volume (weak conviction)"
                else:
                    result["volume_signal"] = "normal volume"
        except Exception as e:
            log.debug("Volume error: %s", e)

    # --- Price change summary ---
    try:
        if len(close) >= 2:
            pct_change = (close.iloc[-1] - close.iloc[-2]) / close.iloc[-2] * 100
            result["candle_change_pct"] = round(float(pct_change), 3)
        if len(close) >= 5:
            pct_5 = (close.iloc[-1] - close.iloc[-5]) / close.iloc[-5] * 100
            result["change_5_bars_pct"] = round(float(pct_5), 3)
    except Exception as e:
        log.debug("Price change error: %s", e)

    return result


def format_indicators_for_prompt(symbol: str, snapshot: dict, indicators: dict) -> str:
    """Build a concise human-readable indicator block for the LLM system prompt."""
    lines: list[str] = []
    name = snapshot.get("name", symbol)
    price = snapshot.get("price", "N/A")
    chg = snapshot.get("change_pct", 0)
    chg_str = f"+{chg}%" if chg >= 0 else f"{chg}%"
    lines.append(f"[{symbol}] {name}: ${price} ({chg_str} 24h)")

    if indicators:
        parts: list[str] = []
        if "rsi" in indicators:
            parts.append(f"RSI={indicators['rsi']} ({indicators.get('rsi_signal', '')})")
        if "macd_cross" in indicators:
            parts.append(f"MACD={indicators['macd_cross']}")
        if "bb_position" in indicators:
            parts.append(f"BB={indicators['bb_position']}")
        if "ema_trend" in indicators:
            parts.append(f"EMA trend: {indicators['ema_trend']}")
        if "stoch_signal" in indicators:
            parts.append(f"Stoch={indicators['stoch_signal']}")
        if "volume_signal" in indicators:
            parts.append(f"Vol={indicators['volume_signal']}")
        if parts:
            lines.append("  Indicators: " + " | ".join(parts))

    return "\n".join(lines)
