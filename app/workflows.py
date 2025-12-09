import random
from app.registry import ToolRegistry

# --- Option A: Code Review Mini-Agent ---

@ToolRegistry.register("extract_functions")
def extract_functions(state: dict):
    """Parses raw code to find functions."""
    code = state.get("code", "")
    # Mocking extraction logic
    if "def " in code:
        funcs = [line.strip() for line in code.split("\n") if line.strip().startswith("def ")]
    else:
        funcs = []
    return {"functions_found": funcs, "logs": "Extracted functions"}

@ToolRegistry.register("check_complexity")
def check_complexity(state: dict):
    """Calculates cyclomatic complexity (mocked)."""
    code = state.get("code", "")
    # Mock logic: longer code = higher complexity
    complexity = len(code) // 10
    return {"complexity_score": complexity}

@ToolRegistry.register("detect_issues")
def detect_issues(state: dict):
    """Finds style or logic issues."""
    issues = []
    code = state.get("code", "")
    
    if "print(" in code:
        issues.append("Avoid print statements, use logging.")
    if len(code) > 200:
        issues.append("File is too large.")
        
    return {"issues": issues, "issue_count": len(issues)}

@ToolRegistry.register("suggest_improvements")
def suggest_improvements(state: dict):
    """Generates fixes."""
    current_code = state.get("code", "")
    issues = state.get("issues", [])
    
    if not issues:
        return {"suggestion": "No changes needed."}

    # Mocking an 'AI' rewrite
    new_code = current_code.replace("print(", "logger.info(")
    
    # Heuristic to simulate gradual improvement
    return {
        "code": new_code, # Update the code in state
        "suggestion": "Applied fixes for logging."
    }

@ToolRegistry.register("evaluate_quality")
def evaluate_quality(state: dict):
    """
    Final decision node. 
    It doesn't update state much, but provides data for the condition.
    """
    issues = state.get("issues", [])
    complexity = state.get("complexity_score", 0)
    
    # Calculate a simple quality score (0-100)
    # Fewer issues + lower complexity = higher score
    score = max(0, 100 - (len(issues) * 20) - complexity)
    
    iteration = state.get("iteration", 0) + 1
    
    return {"quality_score": score, "iteration": iteration}

# --- Condition Logic ---

def should_continue_loop(state: dict) -> str:
    """
    Decides whether to loop back to 'suggest_improvements' or finish.
    """
    score = state.get("quality_score", 0)
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 3)
    target_score = state.get("target_score", 80)

    if score >= target_score:
        return None # Stop, we are good
    
    if iteration >= max_iterations:
        return None # Stop, gave up
    
    # Loop back
    return "suggest_improvements"