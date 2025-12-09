✨Neuro Chain Engine :
A lightweight, Python-based graph engine for building agentic workflows, inspired by LangGraph. It supports nodes, shared state, conditional branching, loops, and background execution.
It supports:
	•	🧩 Node-based execution
	•	🔁 Loops & conditional branching
	•	📦 Shared state propagation
	•	🧠 Background async execution
	•	📡 Real-time WebSocket log streaming

📂 Project Structure
mini-langgraph/
│
├── app/
│   ├── engine.py        # Core graph executor (state, transitions, branching, loops)
│   ├── workflows.py     # Example: Code Review Agent workflow
│   ├── registry.py      # Decorator-based node/tool registry
│   ├── main.py          # FastAPI app with REST + WebSockets
│
├── requirements.txt
├── README.md

🚀 How to Run
1. Setup Environment

# Clone the repository
git clone <your-repo-url>
cd mini-langgraph

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows use: .\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

2. Start the Server
uvicorn app.main:app --reload

The API will be available at http://127.0.0.1:8000.

🧪 Testing the Workflow
You can interact with the engine via the Swagger UI at http://127.0.0.1:8000/docs.

Step 1: Initialize the Graph
POST /demo/setup
This registers the "Code Review Agent" graph in memory.

Step 2: Run the Agent (Background Mode)
POST /graph/run with the following JSON:

{
  "graph_id": "code-review-agent",
  "initial_state": {
    "code": "def hello():\n    print('bad practice')\n    return True",
    "max_iterations": 3,
    "target_score": 90
  }
}

This returns a run_id immediately.

Step 3: Check Status
GET /graph/state/{run_id}

You will see the execution logs and the final cleaned code (e.g., print replaced with logger).

Step 4: Real-time Streaming (WebSocket)
Connect to ws://127.0.0.1:8000/ws/run/code-review-agent using Postman or a WebSocket client to see logs stream in real-time.

✅ What This Engine Supports
1. Nodes: Python functions that read/modify a shared WorkflowState dictionary.
2. Edges & Branching: Static transitions and conditional logic (e.g., looping back if quality checks fail).
3. State Management: Data is passed persistently between steps.
4. Background Execution: Jobs run asynchronously without blocking the API.
5. Real-Time Logs: Supports WebSocket streaming for live execution updates.

🔮 Future Improvements (With more time)
1. Database Persistence: Move state storage from memory to a database to save runs after restart.
2. Distributed Task Queues: Implement Celery or Redis for robust production task handling.
3. Dynamic Graph API: Allow users to define new node structures purely via JSON instead of pre-coded Python classes.

