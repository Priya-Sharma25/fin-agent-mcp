import os
from agent import app
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv

load_dotenv()

def test_agent():
    if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "sk-your-openai-api-key-here":
        print("Please set your OPENAI_API_KEY in backend/.env to run this test.")
        return

    print("--- Starting Agent Test ---")
    query = "What is the current stock price of Apple (AAPL) and Microsoft (MSFT)? Calculate the difference between them."
    
    print(f"User: {query}\n")
    
    # Initialize the state
    state = {"messages": [HumanMessage(content=query)], "retry_count": 0}
    
    # Run the graph
    for event in app.stream(state):
        for key, value in event.items():
            if "messages" in value:
                last_message = value["messages"][-1]
                if last_message.type == "ai":
                    if last_message.tool_calls:
                        print(f"Agent Action: Calling tools {last_message.tool_calls}")
                    elif last_message.content:
                        print(f"Agent Final Response: {last_message.content}")
                elif last_message.type == "tool":
                    print(f"Tool '{last_message.name}' Output: {last_message.content[:200]}...")

if __name__ == "__main__":
    test_agent()
