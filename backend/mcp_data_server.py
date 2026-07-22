from mcp.server.fastmcp import FastMCP
import yfinance as yf
from typing import Dict, Any

# Create the MCP server for Financial Data
mcp = FastMCP("Financial Data Server")

@mcp.tool()
def get_stock_price(ticker: str) -> float:
    """Get the latest closing price for a given stock ticker."""
    stock = yf.Ticker(ticker)
    hist = stock.history(period="1d")
    if hist.empty:
        raise ValueError(f"Could not fetch data for ticker {ticker}")
    return float(hist['Close'].iloc[-1])

@mcp.tool()
def get_historical_prices(ticker: str, period: str = "1mo") -> str:
    """
    Get historical closing prices for a given stock ticker.
    Valid periods: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
    Returns a CSV string.
    """
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    if hist.empty:
        raise ValueError(f"Could not fetch data for ticker {ticker}")
    return hist[['Close']].to_csv()

@mcp.tool()
def get_company_info(ticker: str) -> Dict[str, Any]:
    """Get basic company information (sector, industry, market cap, etc.)."""
    stock = yf.Ticker(ticker)
    info = stock.info
    keys = ["sector", "industry", "marketCap", "forwardPE", "dividendYield", "longBusinessSummary"]
    return {k: info.get(k) for k in keys if k in info}

if __name__ == "__main__":
    # Start the server (stdio by default)
    mcp.run()
