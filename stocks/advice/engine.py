from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

import yaml

from stocks.config import load_config
from stocks.fundamental.service import fetch_fundamental
from stocks.indicators.technical import compute_all, detect_signals
from stocks.storage.db import get_db
from stocks.universe.symbols import normalize_symbol

RISK_TEXT = "本建议由系统规则自动生成，仅供参考，不构成投资建议。投资有风险，决策需谨慎。"

DEFAULT_POLICY = {
    "weights": {
        "macd_golden_cross": 2,
        "rsi_oversold": 1,
        "rsi_overbought": -2,
        "above_ma20": 1,
    },
    "thresholds": {"buy": 2, "sell": -2},
    "news_keywords": {"减持": -2, "业绩下滑": -1, "回购": 1, "增持": 1},
}


class AdviceEngine:
    def __init__(self, policy_path: Path | None = None) -> None:
        cfg = load_config()
        self.policy_path = policy_path or cfg.advice_policy_path
        if not self.policy_path.exists():
            self.policy_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.policy_path, "w", encoding="utf-8") as f:
                yaml.dump(DEFAULT_POLICY, f, allow_unicode=True)

    def _load_policy(self) -> dict:
        with open(self.policy_path, encoding="utf-8") as f:
            p = yaml.safe_load(f) or {}
        for k, v in DEFAULT_POLICY.items():
            p.setdefault(k, v)
        return p

    def advise(self, symbol: str, trigger_event_id: str | None = None, news_title: str | None = None) -> dict:
        sym = normalize_symbol(symbol)
        policy = self._load_policy()
        db = get_db()
        bars = db.get_bars(sym, limit=120)
        if bars.empty:
            from stocks.universe.sync import sync_bars

            sync_bars([sym], days=365)
            bars = db.get_bars(sym, limit=120)
        score = 0.0
        reasons: list[str] = []
        if not bars.empty:
            ind = compute_all(bars)
            signals = detect_signals(ind)
            weights = policy.get("weights", {})
            for s in signals:
                w = weights.get(s, 0)
                score += w
                if w > 0:
                    reasons.append(f"技术信号: {s} (+{w})")
                elif w < 0:
                    reasons.append(f"技术信号: {s} ({w})")
            last = ind.iloc[-1]
            if last.get("close") and last.get("ma20") and last["close"] > last["ma20"]:
                if "above_ma20" not in signals:
                    score += weights.get("above_ma20", 0)
        if news_title:
            for kw, w in policy.get("news_keywords", {}).items():
                if kw in news_title:
                    score += w
                    reasons.append(f"新闻关键词「{kw}」({w:+})")
        try:
            fund = fetch_fundamental(sym)
            pe = fund.get("pe_ttm")
            if pe and pe > 60:
                score -= 1
                reasons.append(f"估值偏高 PE={pe:.1f}")
        except Exception:
            pass

        th = policy.get("thresholds", {})
        if score >= th.get("buy", 2):
            rating = "buy"
        elif score <= th.get("sell", -2):
            rating = "sell"
        else:
            rating = "hold"
        confidence = min(1.0, abs(score) / 5.0)
        if not reasons:
            reasons.append("暂无明显信号，维持观望")
        advice = {
            "id": str(uuid.uuid4()),
            "symbol": sym,
            "rating": rating,
            "confidence": round(confidence, 2),
            "reasons": reasons,
            "risks": [RISK_TEXT],
            "trigger_event_id": trigger_event_id,
            "ts": datetime.now(),
        }
        db.insert_advice(advice)
        return advice
