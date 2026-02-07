"""
Lead Processor Agent Package

A Google ADK agent for processing customer leads with real-time monitoring.
Analyzes conversations, matches categories, extracts user info, and sends to backend.
"""

from .agent import root_agent

__all__ = ["root_agent"]
