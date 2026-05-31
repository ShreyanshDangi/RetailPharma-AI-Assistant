# modules/m4_agent/__init__.py
# Other modules import from M4 like this:
#
#   from modules.m4_agent.graph import run_agent, get_session_status
#
# The graph.py loads LangGraph at import time.
# Only import when needed (API startup).

__all__ = ["run_agent", "get_session_status"]
