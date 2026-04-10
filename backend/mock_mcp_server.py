import json
import sys
from typing import Dict, Any

def get_stock_price(ticker: str) -> str:
    # This is a mock. In a real world, you'd use yfinance or another API.
    # Since we're in a sandbox, we'll return some fake data.
    prices = {
        "AAPL": "190.25",
        "TSLA": "175.40",
        "GOOGL": "150.10",
        "MSFT": "420.50"
    }
    price = prices.get(ticker.upper(), "Price not found")
    return f"The current price of {ticker.upper()} is ${price}."

def main():
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
            
            request = json.loads(line)
            method = request.get("method")
            req_id = request.get("id")
            
            if method == "initialize":
                response = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "MockStock", "version": "1.0.0"}
                    }
                }
            elif method == "tools/list":
                response = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "tools": [
                            {
                                "name": "get_stock_price",
                                "description": "Get the current stock price for a given ticker symbol.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "ticker": {"type": "string", "description": "The stock ticker symbol (e.g., AAPL)"}
                                    },
                                    "required": ["ticker"]
                                }
                            }
                        ]
                    }
                }
            elif method == "tools/call":
                params = request.get("params", {})
                tool_name = params.get("name")
                args = params.get("arguments", {})
                
                if tool_name == "get_stock_price":
                    ticker = args.get("ticker")
                    result = get_stock_price(ticker)
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [{"type": "text", "text": result}]
                        }
                    }
                else:
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32601, "message": "Method not found"}
                    }
            else:
                response = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": "Method not found"}
                }
                
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
            
        except Exception as e:
            # Silence errors for now
            pass

if __name__ == "__main__":
    main()
