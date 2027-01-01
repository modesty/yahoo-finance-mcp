from collections.abc import Awaitable, Callable
from unittest.mock import Mock, patch

import pandas as pd
import pytest

import server


@pytest.mark.parametrize(
    "ticker,expected",
    [
        ("BRK.B", "BRK-B"),
        (" brk/a ", "BRK-A"),
        ("BF.B", "BF-B"),
        ("BRK-B", "BRK-B"),
        ("AAPL", "AAPL"),
        ("SHOP.TO", "SHOP.TO"),
        ("RIO.L", "RIO.L"),
        ("7203.T", "7203.T"),
        ("BBD-B.TO", "BBD-B.TO"),
        ("", ""),
    ],
)
def test_normalize_ticker(ticker: str, expected: str) -> None:
    assert server.normalize_ticker(ticker) == expected


@pytest.mark.parametrize(
    "tool,args",
    [
        (server.get_historical_stock_prices, ()),
        (server.get_stock_info, ()),
        (server.get_yahoo_finance_news, ()),
        (server.get_stock_actions, ()),
        (server.get_financial_statement, ("income_stmt",)),
        (server.get_holder_info, ("major_holders",)),
        (server.get_option_expiration_dates, ()),
        (server.get_option_chain, ("2027-01-15", "calls")),
        (server.get_recommendations, ("recommendations",)),
    ],
)
async def test_tools_normalize_ticker_and_report_errors_to_stderr(
    tool: Callable[..., Awaitable[str]], args: tuple[str, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    with patch("server.yf.Ticker", side_effect=OSError("offline")) as ticker:
        result = await tool("BRK.B", *args)

    ticker.assert_called_once_with("BRK-B")
    assert result.startswith("Error: ") and result.endswith("for BRK.B: offline")
    assert capsys.readouterr() == ("", result + "\n")


@pytest.mark.parametrize(
    "tool,args,company",
    [
        (server.get_stock_info, (), Mock(info={})),
        (server.get_yahoo_finance_news, (), Mock(news=[])),
        (server.get_yahoo_finance_news, (), Mock(news=[{"content": {"contentType": "VIDEO"}}])),
        (server.get_financial_statement, ("income_stmt",), Mock(income_stmt=pd.DataFrame())),
        (server.get_option_expiration_dates, (), Mock(options=())),
    ],
)
async def test_tools_report_empty_results_to_stderr(
    tool: Callable[..., Awaitable[str]],
    args: tuple[str, ...],
    company: Mock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with patch("server.yf.Ticker", return_value=company):
        result = await tool("AAPL", *args)

    assert result.startswith("No ") and "AAPL" in result
    assert capsys.readouterr() == ("", result + "\n")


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
        result = await server.get_yahoo_finance_news("AAPL")

    assert result == (
        "Title: First\nSummary: \nDescription: \nURL: https://example.com/first\n\n"
        "Title: \nSummary: \nDescription: \nURL: "
    )


def test_spot_price_prefers_latest_valid_close() -> None:
    company = Mock(info={"regularMarketPrice": 105})
    company.history.return_value = pd.DataFrame({"Close": [99, 100, None]})
    assert server._spot_price(company) == 100


@pytest.mark.parametrize(
    "history", [pd.DataFrame(), OSError("unavailable")], ids=["empty", "error"]
)
def test_spot_price_falls_back_to_quote(history: pd.DataFrame | OSError) -> None:
    company = Mock(info={"regularMarketPrice": 105})
    company.history.side_effect = [history]
    assert server._spot_price(company) == 105


@pytest.mark.parametrize("quote", [None, 0, -1])
def test_spot_price_unavailable(quote: int | None) -> None:
    company = Mock(info={"regularMarketPrice": quote})
    company.history.return_value = pd.DataFrame()
    assert server._spot_price(company) is None
