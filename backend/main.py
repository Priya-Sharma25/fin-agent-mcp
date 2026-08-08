from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
import json
import os

from agent import app as agent_app

app = FastAPI(
    title="Autonomous Financial Research Agent API",
    description="Backend API with WebSocket streaming for the LangGraph agent",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Autonomous Financial Research Agent API"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()
    if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "sk-your-openai-api-key-here":
        await websocket.send_json({"type": "error", "content": "OPENAI_API_KEY is not configured in the backend."})
        await websocket.close()
        return

    # Maintain conversation history per WebSocket session
    conversation_history = []

    try:
        while True:
            data = await websocket.receive_text()
            try:
                query_data = json.loads(data)
                query = query_data.get("query", "")
            except (json.JSONDecodeError, ValueError):
                query = data
            
            if not query:
                continue

            # Append the new user message to the persistent history
            conversation_history.append(HumanMessage(content=query))
                
            state = {"messages": conversation_history.copy(), "retry_count": 0}
            
            # Use LangGraph's astream_events to get granular trace details
            async for event in agent_app.astream_events(state, version="v2"):
                event_type = event["event"]
                
                if event_type == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if chunk.content:
                        await websocket.send_json({
                            "type": "token",
                            "content": chunk.content
                        })
                    if hasattr(chunk, 'tool_call_chunks') and chunk.tool_call_chunks:
                        for tc in chunk.tool_call_chunks:
                            await websocket.send_json({
                                "type": "tool_call_chunk",
                                "tool": tc.get("name"),
                                "args": tc.get("args")
                            })
                
                elif event_type == "on_tool_start":
                    await websocket.send_json({
                        "type": "tool_start",
                        "tool": event["name"],
                        "input": event["data"].get("input")
                    })
                    
                elif event_type == "on_tool_end":
                    # Some tools might return complex objects, so we stringify the output
                    output_data = event["data"].get("output")
                    if output_data and hasattr(output_data, "content"):
                         output_str = str(output_data.content)
                    else:
                         output_str = str(output_data)
                         
                    await websocket.send_json({
                        "type": "tool_end",
                        "tool": event["name"],
                        "output": output_str
                    })

            # After the stream completes, extract the final AI response and 
            # append it to conversation history for context in the next turn
            final_state = await agent_app.ainvoke({"messages": conversation_history.copy(), "retry_count": 0})
            if final_state and "messages" in final_state:
                # Add all new messages (AI responses, tool calls/results) to history
                new_messages = final_state["messages"][len(conversation_history):]
                conversation_history.extend(new_messages)

            await websocket.send_json({"type": "done"})
            
    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "content": f"Server Error: {str(e)}"})
            await websocket.close()
        except Exception:
            pass
