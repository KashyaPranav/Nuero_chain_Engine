import asyncio
import uuid
import time
import logging
from typing import Any, Dict, List, Optional, Callable
from pydantic import BaseModel, Field
from enum import Enum

# --- 1. Setup Logging ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("WorkflowEngine")

# --- Data Models ---

class WorkflowState(BaseModel):
    data: Dict[str, Any] = Field(default_factory=dict)
    
class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class LogEntry(BaseModel):
    step_name: str
    message: str
    timestamp: float

class RunResult(BaseModel):
    run_id: str
    status: ExecutionStatus
    final_state: Optional[Dict[str, Any]] = None
    logs: List[LogEntry] = []

# --- Core Engine ---

class Node:
    def __init__(self, name: str, func: Callable):
        self.name = name
        self.func = func

class Edge:
    def __init__(self, from_node: str, to_node: Optional[str] = None, condition: Optional[Callable[[Dict], str]] = None):
        self.from_node = from_node
        self.to_node = to_node
        self.condition = condition

    def get_next(self, state: Dict) -> Optional[str]:
        if self.condition:
            return self.condition(state)
        return self.to_node

class Graph:
    def __init__(self, graph_id: str = None):
        self.graph_id = graph_id or str(uuid.uuid4())
        self.nodes: Dict[str, Node] = {}
        self.edges: Dict[str, Edge] = {} 
        self.start_node: Optional[str] = None

    def add_node(self, name: str, func: Callable):
        self.nodes[name] = Node(name, func)
        if not self.start_node:
            self.start_node = name

    def add_edge(self, from_node: str, to_node: str):
        self.edges[from_node] = Edge(from_node, to_node=to_node)

    def add_conditional_edge(self, from_node: str, condition_func: Callable[[Dict], str]):
        self.edges[from_node] = Edge(from_node, condition=condition_func)

class WorkflowEngine:
    def __init__(self):
        self.graphs: Dict[str, Graph] = {}
        self.runs: Dict[str, RunResult] = {}

    def register_graph(self, graph: Graph) -> str:
        self.graphs[graph.graph_id] = graph
        return graph.graph_id

    async def start_run(self, graph_id: str, initial_state: Dict[str, Any]) -> str:
        """
        Starts a run in the BACKGROUND. Returns the run_id immediately.
        """
        if graph_id not in self.graphs:
            raise ValueError("Graph not found")

        run_id = str(uuid.uuid4())
        
        # Initialize Result
        result = RunResult(run_id=run_id, status=ExecutionStatus.PENDING)
        self.runs[run_id] = result

        # Fire and forget: Create a background task
        asyncio.create_task(self._execute_run(run_id, graph_id, initial_state))
        
        return run_id

    async def run_and_wait(self, graph_id: str, initial_state: Dict[str, Any], log_callback: Optional[Callable] = None) -> RunResult:
        """
        Runs and WAITS for the result (used for WebSockets).
        """
        run_id = str(uuid.uuid4())
        result = RunResult(run_id=run_id, status=ExecutionStatus.PENDING)
        self.runs[run_id] = result
        await self._execute_run(run_id, graph_id, initial_state, log_callback)
        return result

    async def _execute_run(self, run_id: str, graph_id: str, initial_state: Dict[str, Any], log_callback: Optional[Callable] = None):
        """
        The actual logic loop.
        """
        logger.info(f"--- Starting Run {run_id} for Graph {graph_id} ---")
        
        result = self.runs[run_id]
        result.status = ExecutionStatus.RUNNING
        
        graph = self.graphs[graph_id]
        current_state = initial_state.copy()
        current_node_name = graph.start_node

        try:
            while current_node_name:
                node = graph.nodes.get(current_node_name)
                if not node:
                    break

                # 1. Log Start
                logger.info(f"[{run_id}] Executing Node: {current_node_name}")
                entry = LogEntry(step_name=current_node_name, message="Executing...", timestamp=time.time())
                result.logs.append(entry)
                if log_callback: await log_callback(entry)

                # 2. Execute Node
                if asyncio.iscoroutinefunction(node.func):
                    updates = await node.func(current_state)
                else:
                    updates = node.func(current_state)

                # 3. Update State
                if updates and isinstance(updates, dict):
                    current_state.update(updates)

                # 4. Log End
                msg = f"Finished. Updates: {list(updates.keys()) if updates else 'None'}"
                result.logs.append(LogEntry(step_name=current_node_name, message=msg, timestamp=time.time()))

                # 5. Next Node
                edge = graph.edges.get(current_node_name)
                if edge:
                    current_node_name = edge.get_next(current_state)
                else:
                    current_node_name = None

            result.status = ExecutionStatus.COMPLETED
            result.final_state = current_state
            logger.info(f"--- Run {run_id} COMPLETED ---")
            
        except Exception as e:
            result.status = ExecutionStatus.FAILED
            err_msg = f"Error in {current_node_name}: {str(e)}"
            logger.error(f"[{run_id}] {err_msg}")
            result.logs.append(LogEntry(step_name=current_node_name or "Unknown", message=err_msg, timestamp=time.time()))