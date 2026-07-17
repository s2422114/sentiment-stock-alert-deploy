# -*- coding: utf-8 -*-
"""
設定ファイル: 監視銘柄マスタとパラメータ
"""

STOCKS = [
    {"ticker": "7203.T", "code": "7203", "name": "トヨタ自動車", "query": "トヨタ自動車"},
    {"ticker": "6758.T", "code": "6758", "name": "ソニーグループ", "query": "ソニー"},
    {"ticker": "9984.T", "code": "9984", "name": "ソフトバンクグループ", "query": "ソフトバンクグループ"},
    {"ticker": "6861.T", "code": "6861", "name": "キーエンス", "query": "キーエンス"},
    {"ticker": "8306.T", "code": "8306", "name": "三菱UFJ", "query": "三菱UFJ"},
]

SIGNAL_WEIGHTS = {
    "w_price": 0.4,       # 価格モメンタムの重み
    "w_sentiment": 0.4,   # センチメントの重み
    "w_agreement": 0.2,   # 一致ボーナスの重み
}

SENTIMENT_HALF_LIFE_HOURS = 24.0   # センチメントの半減期(時間)
PRICE_LOOKBACK_DAYS = 5            # 価格モメンタムを見る日数

SIGNAL_THRESHOLD_STRONG = 0.5   # これ以上で「強い」シグナル
SIGNAL_THRESHOLD_WEAK = 0.2     # これ未満は「静観」