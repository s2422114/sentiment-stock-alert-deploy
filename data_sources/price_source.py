# -*- coding: utf-8 -*-
"""
株価データ取得層

Strategyパターンで実装を差し替え可能にしている。
- YFinancePriceSource: yfinance経由 (プロトタイプの本命)
- SamplePriceSource:   CSVスナップショット (オフラインデモ用の保険)
- 将来: MarketSpeed2PriceSource を追加すれば楽天証券RSSに差し替え可能
"""
from abc import ABC, abstractmethod
from pathlib import Path
import pandas as pd


class PriceSource(ABC):
    """株価取得の抽象基底クラス。"""

    @abstractmethod
    def get_prices(self, ticker: str, days: int = 30) -> pd.DataFrame:
        """指定銘柄の日足を取得する。

        Returns:
            DataFrame with columns: [date, open, high, low, close, volume]
            date昇順。
        """
        raise NotImplementedError
    

class YFinancePriceSource(PriceSource):
    """yfinance経由で株価を取得する実装 (要ネット接続)。"""

    def get_prices(self, ticker: str, days: int = 30) -> pd.DataFrame:
        import yfinance as yf  # 遅延import: サンプルモードでは不要なため

        df = yf.Ticker(ticker).history(period=f"{days}d", interval="1d")
        if df.empty:
            raise RuntimeError(f"価格データが取得できませんでした: {ticker}")
        df = df.reset_index()
        df.columns = [c.lower() for c in df.columns]
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        df = df.dropna(subset=["close"]).reset_index(drop=True)
        return df[["date", "open", "high", "low", "close", "volume"]]
    

class SamplePriceSource(PriceSource):
    """CSVスナップショットから読む実装 (オフラインデモ用)。

    デモ当日にネット障害があってもこのモードで発表を完遂できる。
    """

    def __init__(self, data_dir: str = "sample_data"):
        self.data_dir = Path(data_dir)

    def get_prices(self, ticker: str, days: int = 30) -> pd.DataFrame:
        code = ticker.split(".")[0]  # "7203.T" -> "7203"
        path = self.data_dir / f"prices_{code}.csv"
        if not path.exists():
            raise FileNotFoundError(f"サンプル価格データがありません: {path}")
        df = pd.read_csv(path, parse_dates=["date"])
        return df.tail(days).reset_index(drop=True)