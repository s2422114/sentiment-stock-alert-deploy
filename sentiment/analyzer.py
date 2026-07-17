# -*- coding: utf-8 -*-
"""
感情分析層

- HFBertAnalyzer:    HuggingFaceの日本語BERT系モデル (本命・発表の主役)
- LexiconAnalyzer:   金融極性辞書ベースの軽量実装 (ベースライン兼フォールバック)
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SentimentResult:
    """感情分析の結果。scoreは[-1, +1]。正=ポジティブ。"""
    score: float
    label: str          # "positive" / "negative" / "neutral"
    detail: str = ""    # 判定根拠 (デモで見せると説得力が出る)

class SentimentAnalyzer(ABC):
    @abstractmethod
    def analyze(self, text: str) -> SentimentResult:
        raise NotImplementedError

class HFBertAnalyzer(SentimentAnalyzer):
    """HuggingFace Transformersによる日本語感情分析 (要モデルダウンロード)。

    初回実行時にモデルがダウンロードされるため、発表前に一度実行して
    キャッシュを作っておくこと。
    """

    def __init__(self, model_name: str = "koheiduck/bert-japanese-finetuned-sentiment"):
        from transformers import pipeline  # 遅延import
        self.pipe = pipeline("sentiment-analysis", model=model_name)

    def analyze(self, text: str) -> SentimentResult:
        result = self.pipe(text[:512])[0]  # BERTの入力長制限対策で切り詰め
        label = result["label"].lower()
        confidence = float(result["score"])
        # ラベルと確信度を[-1, +1]スコアに変換
        if "posi" in label:
            score = confidence
            norm_label = "positive"
        elif "nega" in label:
            score = -confidence
            norm_label = "negative"
        else:
            score = 0.0
            norm_label = "neutral"
        return SentimentResult(score=score, label=norm_label,
                               detail=f"BERT確信度 {confidence:.2f}")
    
class LexiconAnalyzer(SentimentAnalyzer):
    """金融極性辞書によるルールベース感情分析。

    ネット接続・モデル不要で動く。BERTのベースライン比較用でもある。
    辞書は金融ニュースの見出しに頻出する語を人手で選定した。
    """

    POSITIVE_WORDS = {
        "上方修正": 1.0, "最高益": 1.0, "増益": 0.8, "増配": 0.8,
        "上昇": 0.6, "好調": 0.7, "拡大": 0.5, "回復": 0.6,
        "提携": 0.5, "買収": 0.4, "新製品": 0.4, "受注": 0.5,
        "過去最高": 0.9, "黒字": 0.6, "急騰": 0.7, "続伸": 0.6,
        "増収": 0.7, "自社株買い": 0.8, "株主還元": 0.6, "好決算": 0.9,
    }
    NEGATIVE_WORDS = {
        "下方修正": -1.0, "減損": -0.9, "減益": -0.8, "減配": -0.8,
        "下落": -0.6, "不振": -0.7, "縮小": -0.5, "悪化": -0.7,
        "リコール": -0.8, "不祥事": -0.9, "赤字": -0.8, "急落": -0.7,
        "続落": -0.6, "減収": -0.7, "訴訟": -0.6, "延期": -0.4,
        "撤退": -0.5, "破産": -1.0, "粉飾": -1.0, "業績懸念": -0.8,
    }

    def analyze(self, text: str) -> SentimentResult:
        hits = []
        total = 0.0
        for word, weight in {**self.POSITIVE_WORDS, **self.NEGATIVE_WORDS}.items():
            if word in text:
                hits.append(word)
                total += weight
        # [-1, +1]にクリップ
        score = max(-1.0, min(1.0, total))
        if score > 0.1:
            label = "positive"
        elif score < -0.1:
            label = "negative"
        else:
            label = "neutral"
        detail = "検出語: " + "、".join(hits) if hits else "極性語なし"
        return SentimentResult(score=score, label=label, detail=detail)

def create_analyzer(prefer_bert: bool = True) -> SentimentAnalyzer:
    """アナライザのファクトリ関数。

    BERTのロードに失敗したら自動で辞書ベースにフォールバックする。
    デモ当日の障害に対する防御。
    """
    if prefer_bert:
        try:
            return HFBertAnalyzer()
        except Exception as e:
            print(f"[warn] BERTモデルのロード失敗、辞書ベースにフォールバック: {e}")
    return LexiconAnalyzer()