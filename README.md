# subscription-auditor

A little side project I built because I got tired of manually scrolling
through my bank statement trying to remember what "QRS Digital Media LLC"
is and whether I'm still getting quietly overcharged by a gym I haven't
been to since January.

Upload a bank statement (CSV or PDF), and a small pipeline of agents
reads it, figures out which charges are recurring, flags anything sketchy
(price hikes, weird merchant names), drafts an email about it, and — if
the draft looks good — lets you send it right from the browser.

Nothing sends anything automatically. Every email requires you to
explicitly type in your credentials and hit send yourself.

---

## What it actually does

1. **Reads your statement** - CSV is used as-is; PDFs get their text
   extracted and parsed into structured transactions
2. **Finds recurring charges** - groups transactions by merchant, ignores
   one-off purchases
3. **Flags anything worth a second look** - price increases, vague or
   suspicious-looking merchant names
4. **Drafts an email** for each flagged charge - e.g. asking a merchant
   to explain a price hike, or asking billing to identify a charge you
   don't recognize
5. **Reviews its own draft** before showing it to you - checks tone,
   factual overreach, and that it isn't rambling
6. **Lets you send it** - you type in the recipient, your email, and an
   app password, and it goes out via SMTP. Nothing is stored anywhere.

## Why multiple agents instead of one big prompt?

I tried the "one giant prompt that does everything" version first and it
worked... okay. It kept inventing account numbers in drafted emails, or
flagging almost every charge because I'd asked it to both "check for
issues" and "draft an email" in the same breath.

Splitting it into agents with one narrow job each fixed most of that:

| Agent | Job | Doesn't do |
|---|---|---|
| **Scanner** | Groups transactions by merchant (plain Python, no LLM) | Any reasoning about whether a charge is a problem |
| **Statement Reader** | Turns a messy PDF into structured transactions | Deciding what's suspicious |
| **Investigator** | Reads the numbers, decides what's worth flagging | Writing anything |
| **Drafter** | Writes an email for a charge it's told is flagged | Deciding what's flagged |
| **Reviewer** | Checks the Drafter's output before a human sees it | Anything except approve/reject |

Each agent doing one thing made this way easier to debug - when
something looked off, I always knew exactly which step to blame instead
of untangling one mega-prompt.

---

## Project structure

```
subscription-auditor/
├── app.py                  # Flask web server (upload -> report -> send email)
├── main.py                 # CLI version - same pipeline, runs in terminal
├── agents.py                # Investigator, Drafter, Reviewer agents (OpenAI API)
├── statement_reader.py     # Reads CSV/PDF uploads into clean transaction data
├── scanner.py               # Plain-Python grouping of recurring charges
├── transactions_sample.csv # Fake sample statement to try things out on
├── templates/
│   └── index.html           # Web UI
├── static/
│   ├── style.css
│   └── app.js
└── requirements.txt
```

---

## Setup

```bash
git clone https://github.com/ranjananubhav7/Subscription-auditor.git
cd Subscription-auditor

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

You'll need an OpenAI API key: https://platform.openai.com/api-keys

**Set it as an environment variable - never paste it into any file in this repo:**
```bash
export OPENAI_API_KEY=your-key-here      # macOS/Linux
# or
$env:OPENAI_API_KEY="your-key-here"      # Windows PowerShell
```

## Running it

**Web version (recommended):**
```bash
python app.py
```
Then open http://localhost:5000, upload a statement, and review the report in your browser.

**CLI version:**
```bash
python main.py
```
Runs against `transactions_sample.csv` by default and prints the report to your terminal. To point it at your own data, export your statement as a CSV with columns `date,merchant,amount` and edit the bottom of `main.py`:
```python
if __name__ == "__main__":
    run("my_real_statement.csv")
```

## Sending emails from the web UI

Gmail requires an **App Password** for this, not your normal password:
1. Turn on 2-Step Verification on your Google account
2. Generate an app password at https://myaccount.google.com/apppasswords
3. Use that (not your real password) in the "Send Email" form

Your email and app password are only used for that one send request and are never written to disk or logged.

---

## A note on security

This is a personal/toy project pattern, not a production one:
- Credentials are typed in per-request, not stored - fine for solo local use, not something to expose to other users as-is
- No OAuth, no encryption at rest, no rate limiting
- **Never commit a real API key or password to this repo.** Use environment variables (see `.gitignore` below), and double check `git status` / `git diff` before pushing if you've ever pasted a key into a file by hand.

---

## Ideas if I ever come back to this

- Read directly from a bank API instead of manual statement uploads
- Add a "Scheduler" agent that reruns the audit monthly and diffs against last time
- Swap the typed-app-password email flow for real OAuth (Gmail API)
- Feed it real usage data (e.g. a gym check-in app) instead of guessing from price/name alone