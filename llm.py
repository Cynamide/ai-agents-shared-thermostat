"""Send one question to the language model and keep track of the money spent."""
import json
import os
import random
import threading
import time
from pathlib import Path

import requests

HERE = Path(__file__).parent
URL = "https://api.deepinfra.com/v1/openai/chat/completions"
SPENDING_FILE = HERE / "spending.json"
SPENDING_LOCK = threading.Lock()  # several questions may be asked at once
AT_ONCE = threading.Semaphore(20)  # DeepInfra refuses calls when there are too many
TRIES = 6
# Total allowed so far, including everything already spent. It only covers the next
# phase (now: the discussion) and is raised by hand when a phase is approved.
LIMIT_USD = 3.00


def read_key():
    """The key lives in .env, which is never published."""
    if "DEEPINFRA_API_TOKEN" in os.environ:
        return os.environ["DEEPINFRA_API_TOKEN"]
    for line in (HERE / ".env").read_text().splitlines():
        if line.startswith("DEEPINFRA_API_TOKEN="):
            return line.split("=", 1)[1]
    raise RuntimeError("No DeepInfra key found")


def spent():
    return json.loads(SPENDING_FILE.read_text())["usd"] if SPENDING_FILE.exists() else 0.0


def balance():
    """Credit left on the DeepInfra account, in dollars, this month's use taken off."""
    reply = requests.get("https://api.deepinfra.com/payment/checklist", timeout=60,
                         headers={"Authorization": f"Bearer {read_key()}"})
    reply.raise_for_status()
    account = reply.json()
    return -account["stripe_balance"] - account["recent"]  # credit is shown as negative


def send(question):
    """Post one question. If the service is busy or the connection drops, try again."""
    for attempt in range(1, TRIES + 1):
        try:
            with AT_ONCE:
                reply = requests.post(URL, headers={"Authorization": f"Bearer {read_key()}"},
                                      json=question, timeout=120)
            busy = reply.status_code == 429 or reply.status_code >= 500
            if not busy or attempt == TRIES:
                reply.raise_for_status()
                return reply
        except (requests.ConnectionError, requests.Timeout):
            if attempt == TRIES:
                raise
        time.sleep(2 ** attempt + random.random())


class UnusableAnswer(Exception):
    """The model twice gave an answer that cannot be used."""


def ask(instructions, situation, problem=lambda answer: None, model="openai/gpt-oss-120b"):
    """Return the model's answer as a dictionary, and what it cost.

    `problem` says what is wrong with an answer, or None. An unusable answer is
    asked for once more; the second time it counts as a failure.
    """
    total, wrong = 0.0, []
    for _ in range(2):
        text, cost = ask_once(instructions, situation, model)
        total += cost
        try:
            answer = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            wrong.append("not readable")
            continue
        found = problem(answer)
        if found is None:
            return answer, total
        wrong.append(found)
    raise UnusableAnswer("; ".join(wrong))


def ask_once(instructions, situation, model):
    with SPENDING_LOCK:
        spent_so_far = spent()
    if spent_so_far >= LIMIT_USD:
        raise RuntimeError(f"Spending limit of ${LIMIT_USD} reached")
    reply = send({
        "model": model,
        "messages": [
            {"role": "system", "content": instructions},
            {"role": "user", "content": situation},
        ],
        "response_format": {"type": "json_object"},
        "reasoning_effort": "low",
        "max_tokens": 2000,
        # Without these two, repeated answers came back as near copies.
        "temperature": 1.0,
        "seed": random.randrange(2**31),
    })
    body = reply.json()
    cost = body["usage"]["estimated_cost"]  # reported by DeepInfra, in dollars
    with SPENDING_LOCK:
        SPENDING_FILE.write_text(json.dumps({"usd": spent() + cost}))
    return body["choices"][0]["message"]["content"], cost
