"""
agents.py

Three agents, each with one job and a narrow system prompt. That's it.
No framework, no orchestration library - just OpenAI chat completion calls
with different instructions, chained together in main.py.

Why three separate agents instead of one big prompt?
- Investigator only ever sees numbers. It never drafts an email, so it
  can't accidentally hallucinate account details into a message.
- Drafter only ever writes text for charges the Investigator already
  flagged - it doesn't decide what's a problem, it just writes the email.
- Reviewer's entire job is to be suspicious of the Drafter's work before
  a human sees it. It's the last line of defense before anything looks
  "send-able".

Splitting responsibilities like this also just makes debugging easier -
if a weird email gets drafted, you know exactly which agent to blame.
"""

import os
import json
import certifi
import httpx
from openai import OpenAI

# macOS's Python install often doesn't have its cert store set up, which
# causes a silent SSL failure when talking to any HTTPS API - not just
# OpenAI's. Pointing httpx at certifi's bundle explicitly sidesteps that
# instead of relying on the OS/shell to have it configured correctly.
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

INVESTIGATOR_PROMPT = """You are a careful personal finance auditor.

You'll be given a JSON list of recurring charges detected on someone's
account. For each charge, decide if it deserves the user's attention.

Flag a charge if:
- The price went up between the first and last charge
- The merchant name looks unfamiliar, generic, or scammy (e.g. vague LLC
  names, initials-only merchants)
- The amount seems unusually high for what the service likely is

Don't flag a charge just because it exists - most subscriptions are fine.
Only flag things a reasonable person would want to double check.

Respond ONLY with valid JSON, a list of objects like:
[
  {"merchant": "...", "flag": "price_increase" | "suspicious_name" | "ok",
   "reason": "one short sentence"}
]
No markdown fences, no commentary, just the JSON array.
"""


def investigate(charge_summaries):
    user_message = json.dumps(charge_summaries, indent=2)
    raw = _call(INVESTIGATOR_PROMPT, user_message)
    return json.loads(_strip_json(raw))


# ---------------------------------------------------------------------------
# Agent 3: Drafter
# ---------------------------------------------------------------------------

DRAFTER_PROMPT = """You draft short, polite, no-nonsense emails on behalf
of a customer, based on a flagged billing issue.

Rules:
- If the flag is "price_increase": draft a short email asking the
  merchant to explain the increase or match the old price.
- If the flag is "suspicious_name": draft a short email asking the
  merchant/billing department to identify the charge, and note the
  customer may dispute it with their bank if unrecognized.
- Keep it under 100 words. No fake specifics like account numbers -
  leave a placeholder like [YOUR ACCOUNT NUMBER] instead.
- Sign off as "[YOUR NAME]".

Respond ONLY with the email body text. No subject line, no commentary.
"""


def draft_email(flagged_charge):
    user_message = json.dumps(flagged_charge, indent=2)
    return _call(DRAFTER_PROMPT, user_message)


# ---------------------------------------------------------------------------
# Agent 4: Reviewer
# ---------------------------------------------------------------------------

REVIEWER_PROMPT = """You review draft emails before a customer sends them.

Check for:
- Placeholder leaks that shouldn't be there (fine to keep [YOUR NAME] etc,
  those are intentional placeholders - don't flag those)
- Overly aggressive or rude tone
- Factual overreach (claiming things we don't actually know, like accusing
  the merchant of fraud)
- Making sure it's actually short and doesn't ramble

Respond ONLY with valid JSON:
{"approved": true|false, "notes": "one short sentence, empty string if approved cleanly"}
No markdown fences, no commentary.
"""


def review_draft(email_text):
    raw = _call(REVIEWER_PROMPT, email_text)
    return json.loads(_strip_json(raw))


# ---------------------------------------------------------------------------
# helper
# ---------------------------------------------------------------------------

def _strip_json(text):
    """The model is usually good about following 'no markdown fences' but
    let's not trust it blindly - strip ```json fences if they sneak in anyway."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return text.strip()
