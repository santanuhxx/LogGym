# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""
FastAPI application for the Log Analysis Environment.

Endpoints:
    - POST /reset:      Reset the environment
    - POST /step:       Execute an action
    - GET  /state:      Get current environment state
    - GET  /schema:     Get action/observation schemas
    - GET  /tasks:      List all tasks with action schema
    - POST /grader:     Get grader score after an episode
    - POST /baseline:   Run baseline inference and return scores
    - WS   /ws:         WebSocket endpoint for persistent sessions
"""

import os
import random

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

try:
    from openenv.core.env_server.http_server import create_app
except Exception as e:
    raise ImportError("openenv is required.") from e

# server/app.py

try:
    from models import LogAnalysisAction, LogAnalysisObservation
    from log_analysis_env_environment import LogAnalysisEnvironment, LOG_SCENARIOS
except (ImportError, ModuleNotFoundError):
    try:
        from ..models import LogAnalysisAction, LogAnalysisObservation
        from .log_analysis_env_environment import LogAnalysisEnvironment, LOG_SCENARIOS
    except (ImportError, ValueError):
        from server.log_analysis_env_environment import LogAnalysisEnvironment, LOG_SCENARIOS


# ---------------------------------------------------------------------------
# Create the core OpenEnv app
# ---------------------------------------------------------------------------
app = create_app(
    LogAnalysisEnvironment,
    LogAnalysisAction,
    LogAnalysisObservation,
    env_name="log_analysis_env",
    max_concurrent_envs=10,
)


# ---------------------------------------------------------------------------
# /tasks — list all tasks with action schema
# ---------------------------------------------------------------------------
@app.get("/tasks")
async def get_tasks():
    """Return all tasks and the action schema required for each step."""
    return JSONResponse({
        "tasks": [
            {
                "id": "task1",
                "name": "Count ERROR lines",
                "difficulty": "easy",
                "description": "Count the number of [ERROR] lines in the server log.",
                "score_range": [0.0, 0.35],
                "action_schema": {
                    "answer": {
                        "type": "string",
                        "description": "A number representing the count of ERROR lines",
                        "example": "5"
                    }
                }
            },
            {
                "id": "task2",
                "name": "Identify guilty service",
                "difficulty": "medium",
                "description": "Identify which service is generating the most errors.",
                "score_range": [0.35, 0.65],
                "action_schema": {
                    "answer": {
                        "type": "string",
                        "description": "The name of the service with the most errors",
                        "example": "database"
                    }
                }
            },
            {
                "id": "task3",
                "name": "Suggest a fix",
                "difficulty": "hard",
                "description": "Recommend a concrete action to resolve the root cause.",
                "score_range": [0.65, 1.0],
                "action_schema": {
                    "answer": {
                        "type": "string",
                        "description": "A description of the fix action to take",
                        "example": "restart the database service and increase connection pool size"
                    }
                }
            }
        ],
        "action_schema": {
            "type": "object",
            "properties": {
                "answer": {
                    "type": "string",
                    "description": "Agent's text answer to the current task question"
                }
            },
            "required": ["answer"]
        }
    })


# ---------------------------------------------------------------------------
# /grader — return grader score after a completed episode
# ---------------------------------------------------------------------------
class GraderRequest(BaseModel):
    log_text: str
    task_id: str
    answer: str


@app.post("/grader")
async def grade_answer(request: GraderRequest):
    """Grade a single task answer and return score."""
    env = LogAnalysisEnvironment()

    # Find matching scenario
    scenario = None
    for s in LOG_SCENARIOS:
        if s["log_text"].strip() == request.log_text.strip():
            scenario = s
            break

    # If no exact match, use first scenario
    if scenario is None:
        scenario = LOG_SCENARIOS[0]

    env._scenario = scenario
    answer = request.answer.strip().lower()

    if request.task_id == "task1":
        score, feedback = env._grade_task1(answer)
    elif request.task_id == "task2":
        score, feedback = env._grade_task2(answer)
    elif request.task_id == "task3":
        score, feedback = env._grade_task3(answer)
    else:
        return JSONResponse({"error": "Invalid task_id. Use task1, task2, or task3."}, status_code=400)

    return JSONResponse({
        "task_id": request.task_id,
        "answer": request.answer,
        "score": score,
        "feedback": feedback,
        "score_range": [0.0, 1.0]
    })


# ---------------------------------------------------------------------------
# /baseline — run rule-based baseline agent and return scores
# ---------------------------------------------------------------------------
@app.post("/baseline")
async def run_baseline():
    """
    Run a rule-based baseline agent against the environment.
    Returns reproducible scores for all 3 tasks across 3 episodes.
    """
    def agent_task1(log_text: str) -> str:
        count = sum(1 for line in log_text.splitlines() if "[ERROR]" in line)
        return str(count)

    def agent_task2(log_text: str) -> str:
        service_errors = {}
        for line in log_text.splitlines():
            if "[ERROR]" in line:
                parts = line.split()
                if len(parts) >= 4:
                    service = parts[3]
                    service_errors[service] = service_errors.get(service, 0) + 1
        if not service_errors:
            return "unknown"
        return max(service_errors, key=service_errors.get)

    def agent_task3(log_text: str, guilty_service: str) -> str:
        fixes = {
            "database": "restart the database service and increase connection pool size",
            "auth_service": "restart the auth service and check redis session store connection",
            "data_pipeline": "fix the input data file path and increase memory limits",
        }
        return fixes.get(guilty_service, "restart the service and check logs for root cause")

    episodes = []
    for i, scenario in enumerate(LOG_SCENARIOS):
        env = LogAnalysisEnvironment()
        env._scenario = scenario
        env._task_level = 1
        env._total_reward = 0.0

        log_text = scenario["log_text"]

        # Task 1
        ans1 = agent_task1(log_text)
        score1, feedback1 = env._grade_task1(ans1.lower())
        env._total_reward += score1
        env._task_level = 2

        # Task 2
        ans2 = agent_task2(log_text)
        score2, feedback2 = env._grade_task2(ans2.lower())
        env._total_reward += score2
        env._task_level = 3

        # Task 3
        ans3 = agent_task3(log_text, ans2)
        score3, feedback3 = env._grade_task3(ans3.lower())
        env._total_reward += score3

        total = min(round(env._total_reward, 3), 1.0)

        episodes.append({
            "episode": i + 1,
            "task1": {"answer": ans1, "score": score1, "feedback": feedback1},
            "task2": {"answer": ans2, "score": score2, "feedback": feedback2},
            "task3": {"answer": ans3, "score": score3, "feedback": feedback3},
            "total_score": total,
        })

    scores = [e["total_score"] for e in episodes]
    return JSONResponse({
        "episodes": episodes,
        "summary": {
            "average_score": round(sum(scores) / len(scores), 3),
            "min_score": min(scores),
            "max_score": max(scores),
            "num_episodes": len(episodes),
        }
    })


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main(host: str = "0.0.0.0", port: int = 8000):
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    main(port=args.port)