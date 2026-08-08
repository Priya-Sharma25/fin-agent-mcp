from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio

app = FastAPI(
    title="Mock Autonomous Financial Research Agent API",
    description="Mock Backend API with WebSocket streaming for the frontend UI",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Mock Autonomous Financial Research Agent API"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()
    
    try:
        while True:
            data = await websocket.receive_text()
            
            # 1. Send some initial tokens
            intro = "I will analyze AAPL's 1-month trend and calculate the average closing price."
            for word in intro.split(" "):
                await websocket.send_json({"type": "token", "content": word + " "})
                await asyncio.sleep(0.05)
                
            await asyncio.sleep(0.5)
            
            # 2. Tool call: fetch_historical_prices
            await websocket.send_json({
                "type": "tool_start",
                "tool": "fetch_historical_prices",
                "input": {"ticker": "AAPL", "period": "1mo"}
            })
            
            await asyncio.sleep(1.5)
            
            # Fake CSV data for the chart
            fake_csv = "Date,Close\n2023-10-01,170.50\n2023-10-02,171.20\n2023-10-03,172.10\n2023-10-04,173.50\n2023-10-05,174.00\n2023-10-06,175.20\n2023-10-07,174.80\n2023-10-08,176.10\n2023-10-09,177.30\n2023-10-10,178.50"
            
            await websocket.send_json({
                "type": "tool_end",
                "tool": "fetch_historical_prices",
                "output": fake_csv
            })
            
            await asyncio.sleep(1.0)
            
            # 3. Tokens before python code
            bridge = "\n\nNow I will use Python to calculate the average closing price."
            for word in bridge.split(" "):
                await websocket.send_json({"type": "token", "content": word + " "})
                await asyncio.sleep(0.05)
                
            await asyncio.sleep(0.5)
            
            # 4. Tool call: run_python_code
            fake_code = "import pandas as pd\nimport numpy as np\ndata = [170.5, 171.2, 172.1, 173.5, 174.0, 175.2, 174.8, 176.1, 177.3, 178.5]\ndf = pd.DataFrame({'Close': data})\navg = df['Close'].mean()\nprint(f'Average Closing Price: ${avg:.2f}')"
            
            await websocket.send_json({
                "type": "tool_start",
                "tool": "run_python_code",
                "input": {"code": fake_code}
            })
            
            await asyncio.sleep(1.5)
            
            await websocket.send_json({
                "type": "tool_end",
                "tool": "run_python_code",
                "output": "Average Closing Price: $174.32"
            })
            
            await asyncio.sleep(1.0)
            
            # 5. Final tokens
            conclusion = "\n\nThe average closing price for AAPL over the selected period is **$174.32**. The chart above shows the price action during this time."
            for word in conclusion.split(" "):
                await websocket.send_json({"type": "token", "content": word + " "})
                await asyncio.sleep(0.05)
                
            await websocket.send_json({"type": "done"})
            
    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        print("Error:", e)
        try:
            await websocket.close()
        except:
            pass
