# -*- coding: utf-8 -*-
"""
オフラインデモ用サンプルデータ生成スクリプト。

4象限すべてのケースが出るようにシナリオ設計している:
  トヨタ: 上昇+ポジ / ソニー: 下落+ネガ / SBG: 急騰+ネガ(乖離)
  キーエンス: 横ばい+中立 / 三菱UFJ: 下落+ポジ(乖離)
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).parent / "sample_data"
OUT.mkdir(exist_ok=True)

rng = np.random.default_rng(42)  # 再現性のためシード固定

# 銘柄ごとの価格シナリオ: (初期値, 日次ドリフト%, ボラ%)
SCENARIOS = {
    "7203": (3000, +0.5, 1.0),    # トヨタ: 上昇
    "6758": (13000, -0.6, 1.2),   # ソニー: 下落
    "9984": (8500, +1.2, 2.0),    # SBG: 急騰・高ボラ
    "6861": (65000, +0.05, 0.8),  # キーエンス: 横ばい
    "8306": (1500, -0.8, 1.1),    # 三菱UFJ: 下落
}

end = datetime.now().replace(hour=15, minute=0, second=0, microsecond=0)
dates = pd.bdate_range(end=end, periods=30)  # 営業日30日分

for code, (base, drift, vol) in SCENARIOS.items():
    closes = [base]
    for _ in range(len(dates) - 1):
        ret = rng.normal(drift, vol) / 100.0
        closes.append(closes[-1] * (1 + ret))
    closes = np.array(closes)
    opens = closes * (1 + rng.normal(0, 0.3, len(closes)) / 100)
    highs = np.maximum(opens, closes) * (1 + abs(rng.normal(0, 0.4, len(closes))) / 100)
    lows = np.minimum(opens, closes) * (1 - abs(rng.normal(0, 0.4, len(closes))) / 100)
    volumes = rng.integers(5_000_000, 20_000_000, len(closes))

    df = pd.DataFrame({
        "date": dates, "open": opens.round(1), "high": highs.round(1),
        "low": lows.round(1), "close": closes.round(1), "volume": volumes,
    })
    df.to_csv(OUT / f"prices_{code}.csv", index=False)

    now = datetime.now()


def ago(hours):
    return (now - timedelta(hours=hours)).isoformat(timespec="seconds")


news = {
    "トヨタ自動車": [
        {"title": "トヨタ自動車、通期業績を上方修正 過去最高益を見込む", "published": ago(3), "source": "サンプル経済新聞"},
        {"title": "トヨタ、新型EVの受注が好調 生産拡大へ", "published": ago(8), "source": "サンプル産業日報"},
        {"title": "トヨタ自動車、増配と自社株買いを発表", "published": ago(20), "source": "サンプルマーケット"},
    ],
    "ソニー": [
        {"title": "ソニーグループ、ゲーム部門不振で減益 通期見通しを下方修正", "published": ago(2), "source": "サンプル経済新聞"},
        {"title": "ソニー、主力製品の販売縮小 市場環境の悪化続く", "published": ago(12), "source": "サンプル産業日報"},
    ],
    "ソフトバンクグループ": [
        {"title": "ソフトバンクグループ株が急騰 AI投資期待で", "published": ago(1), "source": "サンプルマーケット"},
        {"title": "SBG傘下ファンド、投資先の減損リスクに業績懸念の声", "published": ago(6), "source": "サンプル経済新聞"},
        {"title": "ソフトバンクグループの財務悪化を指摘するレポート", "published": ago(15), "source": "サンプルアナリスト"},
    ],
    "キーエンス": [
        {"title": "キーエンス、新型センサーを発表", "published": ago(10), "source": "サンプル産業日報"},
        {"title": "キーエンスの海外売上比率、前年並みで推移", "published": ago(30), "source": "サンプル経済新聞"},
    ],
    "三菱UFJ": [
        {"title": "三菱UFJ、増配を発表 株主還元を強化", "published": ago(4), "source": "サンプルマーケット"},
        {"title": "三菱UFJ、フィンテック企業と提携 新サービス展開へ", "published": ago(18), "source": "サンプル経済新聞"},
    ],
}

with open(OUT / "news.json", "w", encoding="utf-8") as f:
    json.dump(news, f, ensure_ascii=False, indent=2)

print(f"サンプルデータを生成しました: {OUT}")