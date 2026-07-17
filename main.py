# -*- coding: utf-8 -*-
"""
CLI実行エントリポイント: パイプラインを一本通してコンソールに結果を出す。

使い方:
    python3 main.py                # サンプルデータ + 辞書ベース (オフライン)
    python3 main.py --live         # yfinance + Google News (要ネット)
    python3 main.py --live --bert  # さらにBERT感情分析 (要モデルDL)
"""
import argparse
import sys

from config import STOCKS
from data_sources.price_source import YFinancePriceSource, SamplePriceSource
from data_sources.news_source import GoogleNewsRSSSource, SampleNewsSource
from sentiment.analyzer import create_analyzer, LexiconAnalyzer
from signals.generator import generate_signal


def main():
    parser = argparse.ArgumentParser(description="センチメント連動株価アラート")
    parser.add_argument("--live", action="store_true", help="実データ取得 (yfinance + Google News)")
    parser.add_argument("--bert", action="store_true", help="BERT感情分析を使う (未指定なら辞書ベース)")
    args = parser.parse_args()

# --- データソースの選択 (Strategyパターンの切り替え点) ---
    if args.live:
        price_src = YFinancePriceSource()
        news_src = GoogleNewsRSSSource()
        mode = "LIVE"
    else:
        price_src = SamplePriceSource()
        news_src = SampleNewsSource()
        mode = "SAMPLE(オフライン)"

    analyzer = create_analyzer(prefer_bert=args.bert) if args.bert else LexiconAnalyzer()

    print(f"=== センチメント連動アラート [{mode} / {analyzer.__class__.__name__}] ===\n")

    signals = []
    for stock in STOCKS:
        try:
            prices = price_src.get_prices(stock["ticker"], days=30)
            news = news_src.get_news(stock["query"], max_items=5)
            sig = generate_signal(stock, prices, news, analyzer)
            signals.append(sig)
        except Exception as e:
            print(f"[error] {stock['name']}: {e}", file=sys.stderr)

# 複合スコアの絶対値が大きい順に表示 (注目度順)
    signals.sort(key=lambda s: abs(s.composite_score), reverse=True)

    for s in signals:
        print(f"■ {s.code} {s.name}  [{s.signal_label}]")
        print(f"   複合スコア: {s.composite_score:+.3f}  "
              f"(価格モメンタム {s.price_momentum:+.3f} / センチメント {s.sentiment_score:+.3f})")
        print(f"   象限: {s.quadrant}   直近終値: {s.latest_close:,.0f}円 ({s.price_change_pct:+.2f}%)")
        if s.evidence:
            print("   根拠ニュース:")
            for ev in s.evidence[:3]:
                print(f"     [{ev['score']:+.2f}] {ev['title']}  <{ev['detail']}>")
        print()


if __name__ == "__main__":
    main()