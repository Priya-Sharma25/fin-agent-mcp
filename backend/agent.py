import json
from typing import Annotated, TypedDict, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.tools import tool

# Import the actual logic from our MCP servers (For local execution)
# In a full MCP production setup, these would be called over stdio/sse.
from mcp_data_server import get_stock_price, get_historical_prices, get_company_info
from mcp_code_server import execute_python_code

from dotenv import load_dotenv
load_dotenv()

# --- 1. Tools Definition ---
@tool
def fetch_stock_price(ticker: str) -> float:
    """Get the latest closing price for a given stock ticker."""
    return get_stock_price(ticker)

@tool
def fetch_historical_prices(ticker: str, period: str = "1mo") -> str:
    """Get historical closing prices for a given stock ticker."""
    return get_historical_prices(ticker, period)

@tool
def fetch_company_info(ticker: str) -> str:
    """Get basic company information."""
    return json.dumps(get_company_info(ticker))

@tool
def run_python_code(code: str) -> str:
    """Execute Python code in a sandboxed environment with access to pandas as pd and numpy as np."""
    return execute_python_code(code)

tools_list = [fetch_stock_price, fetch_historical_prices, fetch_company_info, run_python_code]

# --- 2. State Definition ---
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    retry_count: int

# --- 3. Node Implementations ---
# Lazy-initialize the LLM so the module can load without an API key
_llm_with_tools = None

def _get_llm():
    """Initialize the LLM once on first use (lazy initialization)."""
    global _llm_with_tools
    if _llm_with_tools is None:
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        _llm_with_tools = llm.bind_tools(tools_list)
    return _llm_with_tools

def agent_node(state: AgentState):
    """Invoke the LLM with the current message history."""
    llm_with_tools = _get_llm()
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}

def tools_node(state: AgentState):
    messages = state["messages"]
    last_message = messages[-1]
    
    tool_responses = []
    has_error = False
    
    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        
        # Find the tool
        tool_func = next((t for t in tools_list if t.name == tool_name), None)
        if tool_func is None:
            tool_responses.append(ToolMessage(
                tool_call_id=tool_call["id"],
                content=f"Error: Tool {tool_name} not found.",
                name=tool_name
            ))
            has_error = True
            continue
            
        try:
            result = tool_func.invoke(tool_args)
            tool_responses.append(ToolMessage(
                tool_call_id=tool_call["id"],
                content=str(result),
                name=tool_name
            ))
        except Exception as e:
            has_error = True
            tool_responses.append(ToolMessage(
                tool_call_id=tool_call["id"],
                content=f"Tool Execution Error: {str(e)}\nPlease self-correct and try again.",
                name=tool_name
            ))
            
    # Update retry count: increment on error, reset on success
    retry_count = state.get("retry_count", 0)
    if has_error:
        retry_count += 1
    else:
        retry_count = 0
        
    return {"messages": tool_responses, "retry_count": retry_count}

# --- 4. Routing Logic ---
def should_continue(state: AgentState) -> Literal["tools", "agent", "__end__"]:
    messages = state["messages"]
    last_message = messages[-1]
    
    # If LLM didn't call any tools, we're done
    if not last_message.tool_calls:
        return "__end__"
        
    retry_count = state.get("retry_count", 0)
    if retry_count >= 3:
        # Max retries reached, just give up and go back to agent to apologize
        return "agent"
        
    return "tools"

# --- 5. Compile the Graph ---
workflow = StateGraph(AgentState)

workflow.add_node("agent", agent_node)
workflow.add_node("tools", tools_node)

workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

# The compiled LangGraph engine
app = workflow.compile()
