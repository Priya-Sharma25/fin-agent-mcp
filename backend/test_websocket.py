import asyncio
import websockets
import json

async def test_ws():
    uri = "ws://127.0.0.1:8000/ws/chat"
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to WebSocket")
            await websocket.send(json.dumps({"query": "Hello! What tools do you have?"}))
            
            while True:
                response = await websocket.recv()
                data = json.loads(response)
                
                if data["type"] == "token":
                    print(data["content"], end="", flush=True)
                elif data["type"] == "tool_start":
                    print(f"\n[Tool Started: {data['tool']}]")
                elif data["type"] == "tool_end":
                    print(f"\n[Tool Finished: {data['tool']}]")
                elif data["type"] == "error":
                    print(f"\nError: {data['content']}")
                    break
                elif data["type"] == "done":
                    print("\n\nStream complete.")
                    break
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_ws())
