from typing import Callable, Dict

class ToolRegistry:
    """
    A simple registry to map string names (from JSON requests) 
    to actual Python functions.
    """
    _registry: Dict[str, Callable] = {}

    @classmethod
    def register(cls, name: str):
        """Decorator to register a function."""
        def decorator(func: Callable):
            cls._registry[name] = func
            return func
        return decorator

    @classmethod
    def get(cls, name: str) -> Callable:
        return cls._registry.get(name)

    @classmethod
    def list_tools(cls):
        return list(cls._registry.keys())