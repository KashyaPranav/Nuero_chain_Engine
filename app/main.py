from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import asyncio
import logging

from app.engine import WorkflowEngine, Graph
from app.registry import ToolRegistry
import app.workflows 

# Setup standard logging for the API
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("API")

app = FastAPI(title="Mini LangGraph Engine")
engine = WorkflowEngine()

# --- WebSocket Manager ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

manager = ConnectionManager()

# --- Models ---
class EdgeModel(BaseModel):
    from_node: str
    to_node: Optional[str] = None
    condition_check: bool = False

class CreateGraphRequest(BaseModel):
    name: str
    nodes: List[str]
    edges: List[EdgeModel]

class RunGraphRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any]

# --- Endpoints ---

@app.get("/")
def home():
    return {"message": "Workflow Engine Ready."}

@app.post("/demo/setup")
def setup_demo_workflow():
    """Sets up the 'code-review-agent' graph."""
    g = Graph(graph_id="code-review-agent")
    g.add_node("extract_functions", ToolRegistry.get("extract_functions"))
    g.add_node("check_complexity", ToolRegistry.get("check_complexity"))
    g.add_node("detect_issues", ToolRegistry.get("detect_issues"))
    g.add_node("suggest_improvements", ToolRegistry.get("suggest_improvements"))
    g.add_node("evaluate_quality", ToolRegistry.get("evaluate_quality"))
    
    g.add_edge("extract_functions", "check_complexity")
    g.add_edge("check_complexity", "detect_issues")
    g.add_edge("detect_issues", "evaluate_quality")
    
    from app.workflows import should_continue_loop
    g.add_conditional_edge("evaluate_quality", should_continue_loop)
    g.add_edge("suggest_improvements", "check_complexity")
    
    engine.register_graph(g)
    return {"graph_id": "code-review-agent", "message": "Demo agent configured."}

@app.post("/graph/run")
async def run_graph_background(request: RunGraphRequest):
    """
    STARTS a run in the background. 
    Returns the run_id immediately. You can check status later.
    """
    if request.graph_id not in engine.graphs:
        raise HTTPException(status_code=404, detail="Graph not found")

    # This is now non-blocking!
    run_id = await engine.start_run(request.graph_id, request.initial_state)
    
    logger.info(f"API received request. Started background run: {run_id}")
    return {"run_id": run_id, "status": "Started in background", "check_url": f"/graph/state/{run_id}"}

@app.get("/graph/state/{run_id}")
def get_run_state(run_id: str):
    """
    Check the status of a background run.
    """
    if run_id not in engine.runs:
        raise HTTPException(status_code=404, detail="Run not found")
    return engine.runs[run_id]

# --- WebSocket for Real-Time (Interactive) Mode ---
@app.websocket("/ws/run/{graph_id}")
async def websocket_endpoint(websocket: WebSocket, graph_id: str):
    await manager.connect(websocket)
    try:
        data = await websocket.receive_json()
        initial_state = data.get("state", {})
        
        async def stream_log(entry):
            # Send log to the UI in real-time
            await manager.send_personal_message(entry.json(), websocket)
            # Add a tiny delay so you can see it happening visually
            await asyncio.sleep(0.5)
            
        # Use the "Wait" version for websockets so we keep the connection open
        result = await engine.run_and_wait(graph_id, initial_state, log_callback=stream_log)
        
        await manager.send_personal_message(f"DONE: {result.json()}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        await manager.send_personal_message(f"Error: {str(e)}", websocket)