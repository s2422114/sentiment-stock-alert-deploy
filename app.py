# -*- coding: utf-8 -*-
"""
Streamlitダッシュボード: デモ用の画面。

実行: streamlit run app.py
"""
import streamlit as st
import pandas as pd

from config import STOCKS
from data_sources.price_source import YFinancePriceSource, SamplePriceSource
from data_sources.news_source import GoogleNewsRSSSource, SampleNewsSource
from sentiment.analyzer import HFBertAnalyzer, LexiconAnalyzer
from signals.generator import generate_signal

st.set_page_config(page_title="センチメント連動アラート", layout="wide")
st.title("📈 センチメント連動型 株価アラート")
st.caption("価格モメンタム × ニュース感情分析 のマルチモーダル・シグナル")

# --- サイドバー: モード切り替え ---
with st.sidebar:
    st.header("設定")
    live = st.toggle("ライブデータ (yfinance + Google News)", value=False,
                     help="OFFのときはオフラインのサンプルデータで動作")
    use_bert = st.toggle("BERT感情分析", value=False,
                         help="OFFのときは金融極性辞書ベース (軽量)")
    st.divider()
    st.markdown("**アーキテクチャ**: データ取得層は抽象化されており、"
                "将来MarketSpeed2 RSSに差し替え可能")
    
price_src = YFinancePriceSource() if live else SamplePriceSource()
news_src = GoogleNewsRSSSource() if live else SampleNewsSource()


@st.cache_resource
def load_bert():
    return HFBertAnalyzer()


if use_bert:
    try:
        analyzer = load_bert()
    except Exception as e:
        st.warning(f"BERTロード失敗、辞書ベースにフォールバック: {e}")
        analyzer = LexiconAnalyzer()
else:
    analyzer = LexiconAnalyzer()

# --- パイプライン実行 ---
signals = []
errors = []
with st.spinner("分析中..."):
    for stock in STOCKS:
        try:
            prices = price_src.get_prices(stock["ticker"], days=30)
            news = news_src.get_news(stock["query"], max_items=5)
            signals.append((generate_signal(stock, prices, news, analyzer), prices))
        except Exception as e:
            errors.append(f"{stock['name']}: {e}")

for msg in errors:
    st.error(msg)

if not signals:
    st.stop()

signals.sort(key=lambda t: abs(t[0].composite_score), reverse=True)

# --- サマリテーブル ---
st.subheader("シグナル一覧 (注目度順)")
rows = []
for s, _ in signals:
    rows.append({
        "コード": s.code, "銘柄": s.name, "シグナル": s.signal_label,
        "複合スコア": s.composite_score, "価格モメンタム": s.price_momentum,
        "センチメント": s.sentiment_score, "象限": s.quadrant,
        "終値": f"{s.latest_close:,.0f}", "変化率": f"{s.price_change_pct:+.2f}%",
    })
df = pd.DataFrame(rows)


def color_score(v):
    """スコアの正負で色を付ける (デモの視認性向上)"""
    if isinstance(v, float):
        if v > 0.2:
            return "background-color: #d4f7d4"
        if v < -0.2:
            return "background-color: #f7d4d4"
    return ""


st.dataframe(
    df.style.map(color_score, subset=["複合スコア", "価格モメンタム", "センチメント"]),
    use_container_width=True, hide_index=True,
)

# --- 銘柄詳細 ---
st.subheader("銘柄詳細")
for s, prices in signals:
    icon = "🔴" if "警戒" in s.signal_label else ("🟢" if "強気" in s.signal_label else "🟡")
    with st.expander(f"{icon} {s.code} {s.name} — {s.signal_label} (複合 {s.composite_score:+.3f})"):
        col1, col2 = st.columns([1, 1])
        with col1:
            st.line_chart(prices.set_index("date")["close"], height=220)
        with col2:
            st.metric("複合スコア", f"{s.composite_score:+.3f}")
            st.metric("価格モメンタム", f"{s.price_momentum:+.3f}",
                      delta=f"{s.price_change_pct:+.2f}% (直近)")
            st.metric("センチメント (時間減衰平均)", f"{s.sentiment_score:+.3f}")
        st.markdown("**根拠ニュース**")
        for ev in s.evidence:
            emoji = "😊" if ev["score"] > 0.1 else ("😟" if ev["score"] < -0.1 else "😐")
            st.markdown(
                f"{emoji} `{ev['score']:+.2f}` {ev['title']}  \n"
                f"　　<small>{ev['source']} / {ev['published'][:16]} / {ev['detail']}</small>",
                unsafe_allow_html=True,
            )