# -*- coding: utf-8 -*-
"""
シグナル生成層

価格モメンタム × センチメント の複合スコアと4象限判定。
このアプリのコンセプト「マルチモーダル融合」の中核。
"""
from dataclasses import dataclass, field
from datetime import datetime
import math

import pandas as pd

from sentiment.analyzer import SentimentAnalyzer
from data_sources.news_source import NewsItem
from config import (SIGNAL_WEIGHTS, SENTIMENT_HALF_LIFE_HOURS,
                    PRICE_LOOKBACK_DAYS,
                    SIGNAL_THRESHOLD_STRONG, SIGNAL_THRESHOLD_WEAK)


@dataclass
class StockSignal:
    """1銘柄分のシグナル判定結果。"""
    code: str
    name: str
    price_momentum: float      # 正規化済み価格モメンタム [-1, +1]目安
    sentiment_score: float     # 時間減衰平均センチメント [-1, +1]
    composite_score: float     # 複合スコア
    quadrant: str              # 4象限ラベル
    signal_label: str          # 「強気」「警戒」など
    evidence: list = field(default_factory=list)  # 根拠ニュース
    latest_close: float = 0.0
    price_change_pct: float = 0.0

def price_momentum(prices: pd.DataFrame, lookback: int = PRICE_LOOKBACK_DAYS) -> tuple[float, float]:
    """直近リターンをtanhで[-1,+1]に圧縮したモメンタムを返す。

    tanhを使う理由: 外れ値(ストップ高など)でスコアが振り切れるのを防ぎつつ、
    通常の変動(±数%)には敏感に反応させるため。±5%でおよそ±0.76になる。
    """
    if len(prices) < 2:
        return 0.0, 0.0
    recent = prices.tail(lookback + 1)
    start = float(recent.iloc[0]["close"])
    end = float(recent.iloc[-1]["close"])
    change_pct = (end - start) / start * 100.0
    momentum = math.tanh(change_pct / 5.0)  # 5%変化 ≒ 0.76
    return momentum, change_pct

def decayed_sentiment(news_scores: list[tuple[NewsItem, float]],
                      now: datetime | None = None) -> float:
    """時間減衰付き加重平均センチメント。

    重み w = 0.5^(経過時間 / 半減期)
    新しいニュースほど市場への影響が大きいという仮定を数式化したもの。
    """
    if not news_scores:
        return 0.0
    now = now or datetime.now()
    weighted_sum = 0.0
    weight_total = 0.0
    for item, score in news_scores:
        age_hours = max(0.0, (now - item.published).total_seconds() / 3600.0)
        w = 0.5 ** (age_hours / SENTIMENT_HALF_LIFE_HOURS)
        weighted_sum += w * score
        weight_total += w
    return weighted_sum / weight_total if weight_total > 0 else 0.0

def quadrant_label(momentum: float, sentiment: float) -> tuple[str, str]:
    """4象限判定。(象限名, シグナルラベル) を返す。"""
    up = momentum >= 0
    pos = sentiment >= 0
    if up and pos:
        return "価格↑ × ポジ", "強気"
    if not up and not pos:
        return "価格↓ × ネガ", "警戒"
    if up and not pos:
        return "価格↑ × ネガ", "乖離(過熱?)"
    return "価格↓ × ポジ", "乖離(逆張り?)"


def composite(momentum: float, sentiment: float) -> float:
    """複合スコア S = w1*momentum + w2*sentiment + w3*一致ボーナス"""
    w = SIGNAL_WEIGHTS
    agreement = momentum * sentiment  # 符号一致なら正
    bonus = max(0.0, agreement)       # 一致したときだけボーナス
    score = (w["w_price"] * momentum
             + w["w_sentiment"] * sentiment
             + w["w_agreement"] * math.copysign(bonus, momentum))
    return max(-1.0, min(1.0, score))

def generate_signal(stock: dict, prices: pd.DataFrame,
                    news: list[NewsItem],
                    analyzer: SentimentAnalyzer) -> StockSignal:
    """1銘柄分のパイプライン: 特徴量化 → 複合スコア → ラベル判定"""
    momentum, change_pct = price_momentum(prices)

    # 各ニュースを感情分析
    scored = []
    evidence = []
    for item in news:
        result = analyzer.analyze(item.title)
        scored.append((item, result.score))
        evidence.append({
            "title": item.title,
            "score": result.score,
            "label": result.label,
            "detail": result.detail,
            "published": item.published.isoformat(),
            "source": item.source,
        })

    senti = decayed_sentiment(scored)
    comp = composite(momentum, senti)
    quad, label = quadrant_label(momentum, senti)

    # 複合スコアの絶対値でラベルを強弱補正
    if abs(comp) >= SIGNAL_THRESHOLD_STRONG:
        label = f"強い{label}" if "乖離" not in label else label
    elif abs(comp) < SIGNAL_THRESHOLD_WEAK:
        label = "静観"

    return StockSignal(
        code=stock["code"], name=stock["name"],
        price_momentum=round(momentum, 3),
        sentiment_score=round(senti, 3),
        composite_score=round(comp, 3),
        quadrant=quad, signal_label=label,
        evidence=evidence,
        latest_close=float(prices.iloc[-1]["close"]) if len(prices) else 0.0,
        price_change_pct=round(change_pct, 2),
    )