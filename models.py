"""
Data models for the Log Analysis Environment.

An agent is given real-world style server logs and must:
- Task 1 (Easy):   Count the number of ERROR lines
- Task 2 (Medium): Identify which service is causing the most errors
- Task 3 (Hard):   Suggest a fix action for the root cause
"""

from typing import Optional
from openenv.core.env_server.types import Action, Observation
from pydantic import Field


class LogAnalysisAction(Action):
    """
    Action submitted by the agent.

    The agent reads the log and submits an answer string.
    Examples:
        Task 1: "3"
        Task 2: "database"
        Task 3: "restart the database service and check connection pool limits"
    """
    answer: str = Field(..., description="Agent's answer to the current task")


class LogAnalysisObservation(Observation):
    """
    Observation returned to the agent after each step.
    """
    # The raw log the agent must analyze
    log_text: str = Field(default="", description="Server log text to analyze")

    # Which task level is active: 1, 2, or 3
    task_level: int = Field(default=1, description="Current task level (1=easy, 2=medium, 3=hard)")

    # Human-readable question for the current task
    task_question: str = Field(default="", description="Question the agent must answer")

    # Feedback after the agent submits an answer
    feedback: str = Field(default="", description="Feedback on the agent's last answer")

    # Whether all 3 tasks are complete
    all_tasks_done: bool = Field(default=False, description="True when all tasks are completed")
