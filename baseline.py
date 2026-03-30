"""
Optimized Baseline inference script for LogGym (Log Analysis Environment).
"""

import asyncio
import os
import re
from openai import OpenAI
# Import using the package structure
try:
    from client import LogAnalysisEnv
    from models import LogAnalysisAction, LogAnalysisObservation
except ImportError:
    from client import LogAnalysisEnv
    from models import LogAnalysisAction

# ---------------------------------------------------------------------------
# Setup OpenAI-compatible client (Using Llama 3.1 for stability)
# ---------------------------------------------------------------------------
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.groq.com/openai/v1")
# Updated to a currently supported Groq model
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "llama-3.1-8b-instant")

if not OPENAI_API_KEY:
    print("⚠️  Warning: OPENAI_API_KEY not found. Please set it for LLM evaluation.")

client = OpenAI(
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_BASE_URL,
)

# ---------------------------------------------------------------------------
# Optimized LLM Agent
# ---------------------------------------------------------------------------
def ask_llm(system_prompt: str, user_prompt: str) -> str:
    """Call the LLM and return its response."""
    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0, # Keep it deterministic
            max_tokens=150,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error: {str(e)}"

def agent_answer(log_text: str, task_level: int, task_question: str) -> str:
    """LLM agent answers with task-specific prompt engineering."""

    system_prompt = """You are a Senior SRE and DevOps Engineer.
Your goal is to solve infrastructure incidents by analyzing logs.
CRITICAL RULES:
1. For Task 1: Count ONLY the lines starting with '[ERROR]'. Reply with just the NUMBER.
2. For Task 2: Identify the service name immediately after the timestamp in the [ERROR] lines. Reply with just the NAME (e.g. 'database').
3. For Task 3: Provide a technical fix. Use standard terms like 'connection pool', 'increase memory', 'refresh token', or 'restart service' to ensure the grader captures your solution."""

    user_prompt = f"""[ENVIRONMENT STATE]
Current Task Level: {task_level}
Question: {task_question}

[RAW SERVER LOGS]
{log_text}

Provide your concise answer below:"""

    return ask_llm(system_prompt, user_prompt)

# ---------------------------------------------------------------------------
# Run one full episode
# ---------------------------------------------------------------------------
async def run_episode(env, episode_num: int) -> float:
    print(f"\n{'='*60}")
    print(f"Episode {episode_num}")
    print(f"{'='*60}")

    result = await env.reset()
    obs = result.observation
    print(f"\n[LOG PREVIEW]\n{obs.log_text[:200]}...\n")

    final_reward = 0.0

    # Max 5 steps to complete 3 levels
    for step in range(1, 6):
        print(f"--- Step {step} ---")
        print(f"Task Level : {obs.task_level}")
        print(f"Question   : {obs.task_question}")

        answer = agent_answer(obs.log_text, obs.task_level, obs.task_question)
        print(f"LLM Answer : {answer}")

        result = await env.step(LogAnalysisAction(answer=answer))
        obs = result.observation
        final_reward = result.reward

        print(f"Feedback   : {obs.feedback}")
        print(f"Reward     : {final_reward:.3f}")
        print()

        if obs.all_tasks_done or result.done:
            print(f"✅ Episode Finished Successfully!")
            break

    return final_reward

# ---------------------------------------------------------------------------
# Main Execution
# ---------------------------------------------------------------------------
async def main():
    # Toggle between localhost and HuggingFace Space URL
    ENV_URL = "http://localhost:8000" 
    # ENV_URL = "https://santanu-haldar-loggym.hf.space"

    print("Log Analysis Environment — LLM Baseline Evaluation")
    print(f"Model: {OPENAI_MODEL}")
    print(f"Target: {ENV_URL}")
    print("=" * 60)

    NUM_EPISODES = 3
    scores = []

    try:
        async with LogAnalysisEnv(base_url=ENV_URL) as env:
            for i in range(1, NUM_EPISODES + 1):
                score = await run_episode(env, i)
                scores.append(score)
    except Exception as e:
        print(f"❌ Connection Error: {e}. Make sure your server is running!")
        return

    if scores:
        print(f"\n{'='*60}")
        print(f"Final Results over {len(scores)} episodes:")
        print(f"  Average Score: {sum(scores)/len(scores):.3f}")
        print(f"  Min Score    : {min(scores):.3f}")
        print(f"  Max Score    : {max(scores):.3f}")
        print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())