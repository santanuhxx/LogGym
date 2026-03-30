# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

import random
from uuid import uuid4
from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import State

try:
    from ..models import LogAnalysisAction, LogAnalysisObservation
except ImportError:
    from models import LogAnalysisAction, LogAnalysisObservation

# ---------------------------------------------------------------------------
# Scenarios with expanded keywords for better LLM grading
# ---------------------------------------------------------------------------
LOG_SCENARIOS = [
    {
        "log_text": """[INFO]  2024-01-15 08:00:01 auth_service    - User login successful: user_id=1042
[ERROR] 2024-01-15 08:00:03 database        - Connection timeout after 30s: pool exhausted
[WARN]  2024-01-15 08:00:05 api_gateway     - High latency detected: 2300ms
[ERROR] 2024-01-15 08:00:07 database        - Query failed: deadlock detected on table orders
[INFO]  2024-01-15 08:00:09 auth_service    - Token refreshed: user_id=2201
[ERROR] 2024-01-15 08:00:11 database        - Connection timeout after 30s: pool exhausted
[WARN]  2024-01-15 08:00:13 api_gateway     - Retry attempt 2 for /api/orders
[ERROR] 2024-01-15 08:00:15 database        - Max connections reached: 100/100
[INFO]  2024-01-15 08:00:17 cache_service   - Cache hit ratio: 0.42
[ERROR] 2024-01-15 08:00:19 api_gateway     - Request failed: upstream database unavailable""",
        "error_count": 5,
        "guilty_service": "database",
        "fix_keywords": ["connection pool", "pool size", "database", "connection", "restart", "increase", "timeout"],
    },
    {
        "log_text": """[INFO]  2024-01-16 10:00:01 web_server      - Request received: GET /home user_id=501
[ERROR] 2024-01-16 10:00:02 auth_service    - JWT token expired: user_id=501
[ERROR] 2024-01-16 10:00:03 auth_service    - Invalid token signature detected
[INFO]  2024-01-16 10:00:04 web_server      - Request received: POST /login user_id=502
[ERROR] 2024-01-16 10:00:05 auth_service    - Brute force detected: 10 failed logins ip=192.168.1.10
[WARN]  2024-01-16 10:00:06 web_server      - Slow response: 1800ms for /dashboard
[ERROR] 2024-01-16 10:00:07 auth_service    - Session store unreachable: Redis connection refused
[INFO]  2024-01-16 10:00:08 database        - Query completed in 12ms
[WARN]  2024-01-16 10:00:09 cache_service   - Cache miss ratio high: 0.78
[INFO]  2024-01-16 10:00:10 web_server      - Static assets served successfully""",
        "error_count": 4,
        "guilty_service": "auth_service",
        "fix_keywords": ["redis", "session", "restart", "auth", "token", "refresh", "mechanism", "expired"],
    }
]

class LogAnalysisEnvironment(Environment):
    SUPPORTS_CONCURRENT_SESSIONS: bool = True

    def __init__(self):
        self._state = State(episode_id=str(uuid4()), step_count=0)
        self._scenario = LOG_SCENARIOS[0]
        self._task_level = 1
        self._total_reward = 0.0

    def reset(self) -> LogAnalysisObservation:
        self._state = State(episode_id=str(uuid4()), step_count=0)
        self._scenario = random.choice(LOG_SCENARIOS)
        self._task_level = 1
        self._total_reward = 0.0
        
        return LogAnalysisObservation(
            log_text=self._scenario["log_text"],
            task_level=1,
            task_question="Task 1: How many ERROR lines are in this log? Reply with just a number.",
            feedback="New episode started. Focus on lines starting with [ERROR].",
            all_tasks_done=False,
            done=False,
            reward=0.0,
        )

    def step(self, action: LogAnalysisAction) -> LogAnalysisObservation:
        self._state.step_count += 1
        answer = action.answer.strip().lower()
        
        # --- Task Logic ---
        if self._task_level == 1:
            reward, feedback = self._grade_task1(answer)
            self._total_reward += reward
            self._task_level = 2 # Always move to level 2 after an attempt
            return LogAnalysisObservation(
                log_text=self._scenario["log_text"],
                task_level=2,
                task_question="Task 2: Which service is causing the most errors? Reply with just the service name.",
                feedback=feedback,
                all_tasks_done=False,
                done=False,
                reward=round(self._total_reward, 3),
            )

        elif self._task_level == 2:
            reward, feedback = self._grade_task2(answer)
            self._total_reward += reward
            self._task_level = 3
            return LogAnalysisObservation(
                log_text=self._scenario["log_text"],
                task_level=3,
                task_question="Task 3: What action would you take to fix the root cause? Describe your fix.",
                feedback=feedback,
                all_tasks_done=False,
                done=False,
                reward=round(self._total_reward, 3),
            )

        elif self._task_level == 3:
            reward, feedback = self._grade_task3(answer)
            self._total_reward += reward
            final_reward = min(self._total_reward, 1.0)
            return LogAnalysisObservation(
                log_text=self._scenario["log_text"],
                task_level=3,
                task_question="Environment interaction complete.",
                feedback=f"{feedback} | Episode Finished.",
                all_tasks_done=True,
                done=True,
                reward=round(final_reward, 3),
            )

        return self.reset()

    @property
    def state(self) -> State:
        return self._state

    # ------------------------------------------------------------------
    # Improved Graders
    # ------------------------------------------------------------------
    def _grade_task1(self, answer: str):
        correct = self._scenario["error_count"]
        try:
            # Extract only digits from LLM answer if it's verbose
            nums = [int(s) for s in answer.split() if s.isdigit()]
            guessed = nums[0] if nums else int(answer)
        except:
            return 0.0, f"Invalid format. Correct was {correct}."

        if guessed == correct:
            return 0.35, "Correct! Task 1 passed."
        elif abs(guessed - correct) == 1:
            return 0.20, f"Close (off-by-one). Correct was {correct}. Moving to Task 2."
        return 0.0, f"Incorrect. Correct was {correct}. Moving to Task 2."

    def _grade_task2(self, answer: str):
        correct = self._scenario["guilty_service"]
        if correct in answer:
            return 0.30, f"Correct! {correct} identified."
        return 0.0, f"Incorrect. It was {correct}."

    def _grade_task3(self, answer: str):
        keywords = self._scenario["fix_keywords"]
        matched = [kw for kw in keywords if kw in answer]
        score = (len(matched) / len(keywords)) * 0.35
        
        if len(matched) >= 3:
            return score, "Excellent analysis and fix suggeston."
        elif len(matched) >= 1:
            return score, "Partial credit for identifying key fix components."
        return 0.0, "The fix suggestion was too vague."