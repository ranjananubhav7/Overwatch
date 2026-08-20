import os
import json
import certifi
import httpx
from openai import OpenAI

http_client = httpx.Client(verify=certifi.where())

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY"),
    http_client=http_client,
)
MODEL = "gpt-4o-mini"


def _call(system_prompt, user_message):
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=1024,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    )
    return response.choices[0].message.content


# ---------------------------------------------------------------------------
# Agent 2: Investigator
# ---------------------------------------------------------------------------

def investigate(charge_summaries):
    user_message = json.dumps(charge_summaries, indent=2)
    raw = _call(INVESTIGATOR_PROMPT, user_message)
    return json.loads(_strip_json(raw))


# ---------------------------------------------------------------------------
# Agent 3: Drafter
# ---------------------------------------------------------------------------


def draft_email(flagged_charge):
    user_message = json.dumps(flagged_charge, indent=2)
    return _call(DRAFTER_PROMPT, user_message)


# ---------------------------------------------------------------------------
# Agent 4: Reviewer
# ---------------------------------------------------------------------------


def review_draft(email_text):
    raw = _call(REVIEWER_PROMPT, email_text)
    return json.loads(_strip_json(raw))


# ---------------------------------------------------------------------------
# helper
# ---------------------------------------------------------------------------

def _strip_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return text.strip()
