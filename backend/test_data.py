import json
from mcp_data_server import get_stock_price, get_historical_prices, get_company_info

def test_data():
    print("Testing get_stock_price for AAPL:")
    try:
        price = get_stock_price("AAPL")
        print(f"AAPL Price: {price}\n")
    except Exception as e:
        print(f"Error: {e}\n")

    print("Testing get_company_info for AAPL:")
    try:
        info = get_company_info("AAPL")
        print(f"AAPL Info: {json.dumps(info, indent=2)}\n")
    except Exception as e:
        print(f"Error: {e}\n")

if __name__ == "__main__":
    test_data()
