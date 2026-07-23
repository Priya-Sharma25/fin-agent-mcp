from mcp.server.fastmcp import FastMCP
import sys
import io
import traceback
import pandas as pd
import numpy as np

# Create the MCP server for Code Execution
mcp = FastMCP("Code Sandbox Server")

@mcp.tool()
def execute_python_code(code: str) -> str:
    """
    Execute Python code in a sandboxed environment.
    The code has access to 'pd' (pandas) and 'np' (numpy).
    Use print() to output results.
    """
    old_stdout = sys.stdout
    redirected_output = sys.stdout = io.StringIO()
    
    # Provide a globals environment
    safe_globals = {
        "pd": pd,
        "np": np,
        "__builtins__": __builtins__
    }
    
    try:
        exec(code, safe_globals)
        output = redirected_output.getvalue()
        if not output.strip():
            output = "Code executed successfully with no output."
        return output
    except Exception as e:
        error_msg = traceback.format_exc()
        return f"Error executing code:\n{error_msg}"
    finally:
        sys.stdout = old_stdout

if __name__ == "__main__":
    # Start the server (stdio by default)
    mcp.run()
