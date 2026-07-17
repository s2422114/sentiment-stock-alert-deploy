# センチメント連動型 株価アラート (プロトタイプ)

価格モメンタム × ニュース感情分析のマルチモーダル・シグナル生成アプリ。
ゼミ発表用プロトタイプ。

## デモ動画

**発表デモはこちらの動画をご覧ください**: https://youtu.be/BhyyoXoYSMg

## アーキテクチャ
[データ取得層]  PriceSource / NewsSource (抽象基底クラス)
│          ├─ サンプル実装 (オフラインデモ用)
│          ├─ yfinance / Google News RSS 実装 (ライブ)
│          └─ (将来) MarketSpeed2 実装
▼
[感情分析層]    SentimentAnalyzer
│          ├─ LexiconAnalyzer (金融極性辞書・ベースライン)
│          └─ HFBertAnalyzer (日本語BERT・本命)
▼
[シグナル生成層] 価格モメンタム(tanh) × 時間減衰センチメント
│          → 複合スコア + 4象限判定
▼
[表示層]        CLI (main.py) / Streamlit (app.py)

## セットアップ

```bash
# 必須
python3 -m pip install pandas numpy yfinance feedparser streamlit

# BERT感情分析を使う場合 (初回に約450MBのモデルDLあり)
python3 -m pip install transformers torch fugashi ipadic unidic-lite
```

APIキーは一切不要。

## 実行

```bash
# 1. サンプルデータ生成 (初回のみ)
python3 make_sample_data.py

# 2. CLI実行
python3 main.py            # オフライン (サンプルデータ + 辞書)
python3 main.py --live     # ライブデータ
python3 main.py --live --bert

# 3. ダッシュボード
python3 -m streamlit run app.py
```

## シグナルロジック

複合スコア S = 0.4×価格モメンタム + 0.4×センチメント + 0.2×一致ボーナス

- 価格モメンタム: 直近5営業日リターンを tanh(x/5%) で [-1,+1] に圧縮
- センチメント: 各ニュースのスコアを半減期24hの時間減衰で加重平均
- 一致ボーナス: 価格とセンチメントの符号が一致したときのみ加点
- 4象限: 価格↑↓ × センチメント± → 強気 / 警戒 / 乖離(過熱?) / 乖離(逆張り?)

## 制約 (発表で言及)

- シグナルの統計的優位性は未検証 (今後バックテストで評価予定)
- 極性辞書の重みとシグナルの各種パラメータは経験則ベース
- ニュースの少ない小型株ではセンチメントが計算できない
