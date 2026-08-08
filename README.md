# Autonomous Financial Research Agent

An autonomous financial research assistant powered by LangGraph and MCP. It fetches live market data, executes Python code for quantitative analysis, and streams real-time reasoning to a React frontend.

## Features
- **Data Fetching (MCP)**: yfinance integration for market data.
- **Code Execution (MCP)**: Python REPL for safe execution of pandas/numpy scripts.
- **Agent Planning**: LangGraph state machine with automatic self-correction.
- **Real-time Streaming**: WebSockets for live token-by-token reasoning traces.
- **Modern UI**: React and Tailwind CSS frontend with Recharts visualization.

## Screenshots

<img width="1866" height="1074" alt="image" src="https://github.com/user-attachments/assets/23d80415-4f19-42d7-ba28-28af7f287bb1" />


## Tech Stack
- **Backend**: Python 3.11+, FastAPI, LangGraph, Model Context Protocol (MCP)
- **Frontend**: React (TypeScript), Vite, Tailwind CSS, Recharts
- **Libraries**: yfinance, pandas, websockets

## Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- An OpenAI API Key (for GPT-4o)

### Backend
```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure your API key
cp .env.example .env
# Edit .env and replace the placeholder with your actual OpenAI API key

# Start the server
uvicorn main:app --reload

### No API Key? Run the Mock Server
If you don't have an OpenAI API key but want to see the UI, animations, and charts in action, you can run the mock server instead:
```bash
uvicorn mock_server:app --reload
```


### Frontend
```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

Open the Vite URL (usually http://localhost:5173) in your browser and start chatting with the agent!
