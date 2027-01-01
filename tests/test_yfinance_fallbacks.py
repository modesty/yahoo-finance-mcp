from unittest.mock import Mock, patch

import pandas as pd
import pytest

from server import _spot_price, get_yahoo_finance_news


@pytest.mark.asyncio
async def test_get_yahoo_finance_news_nullable_fields() -> None:
    stories = [
        {"content": None},
        {"content": {"contentType": "VIDEO"}},
        {
            "content": {
                "contentType": "STORY",
                "title": "First",
                "summary": None,
                "description": None,
                "canonicalUrl": None,
                "clickThroughUrl": {"url": "https://example.com/first"},
            }
        },
        {"content": {"contentType": "STORY", "title": None, "canonicalUrl": None}},
    ]
    with patch("server.yf.Ticker") as ticker:
        ticker.return_value.news = stories
        result = await get_yahoo_finance_news("AAPL")

    assert result == (
        "Title: First\nSummary: \nDescription: \nURL: https://example.com/first\n\n"
        "Title: \nSummary: \nDescription: \nURL: "
    )


def test_spot_price_prefers_latest_valid_close() -> None:
    company = Mock(info={"regularMarketPrice": 105})
    company.history.return_value = pd.DataFrame({"Close": [99, 100, None]})
    assert _spot_price(company) == 100


@pytest.mark.parametrize(
    "history", [pd.DataFrame(), OSError("unavailable")], ids=["empty", "error"]
)
def test_spot_price_falls_back_to_quote(history: pd.DataFrame | OSError) -> None:
    company = Mock(info={"regularMarketPrice": 105})
    company.history.side_effect = [history]
    assert _spot_price(company) == 105


@pytest.mark.parametrize("quote", [None, 0, -1])
def test_spot_price_unavailable(quote: int | None) -> None:
    company = Mock(info={"regularMarketPrice": quote})
    company.history.return_value = pd.DataFrame()
    assert _spot_price(company) is None
