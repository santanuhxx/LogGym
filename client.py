"""Log Analysis Environment Client."""

from typing import Dict

from openenv.core import EnvClient
from openenv.core.client_types import StepResult
from openenv.core.env_server.types import State

from models import LogAnalysisAction, LogAnalysisObservation


class LogAnalysisEnv(
    EnvClient[LogAnalysisAction, LogAnalysisObservation, State]
):
    """
    Client for the Log Analysis Environment.

    Connects to the running server and provides reset/step/state APIs.

    Example:
        >>> async with LogAnalysisEnv(base_url="http://localhost:8000") as env:
        ...     result = await env.reset()
        ...     print(result.observation.task_question)
        ...     result = await env.step(LogAnalysisAction(answer="5"))
        ...     print(result.reward)
    """

    def _step_payload(self, action: LogAnalysisAction) -> Dict:
        """Convert LogAnalysisAction to JSON payload."""
        return {
            "answer": action.answer,
        }

    def _parse_result(self, payload: Dict) -> StepResult[LogAnalysisObservation]:
        """Parse server response into StepResult[LogAnalysisObservation]."""
        obs_data = payload.get("observation", {})
        observation = LogAnalysisObservation(
            log_text=obs_data.get("log_text", ""),
            task_level=obs_data.get("task_level", 1),
            task_question=obs_data.get("task_question", ""),
            feedback=obs_data.get("feedback", ""),
            all_tasks_done=obs_data.get("all_tasks_done", False),
            done=payload.get("done", False),
            reward=payload.get("reward", 0.0),
            metadata=obs_data.get("metadata", {}),
        )

        return StepResult(
            observation=observation,
            reward=payload.get("reward", 0.0),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: Dict) -> State:
        """Parse server response into State object."""
        return State(
            episode_id=payload.get("episode_id"),
            step_count=payload.get("step_count", 0),
        )
