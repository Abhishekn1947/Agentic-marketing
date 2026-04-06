"""Shared state for the multi-agent supervisor graph."""
from typing import Annotated
from langgraph.graph import MessagesState


class SupervisorState(MessagesState):
    next_agent: str
    agent_name: str
    tools_called: list[str]
