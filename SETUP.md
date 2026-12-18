# SETUP GUIDE (Windows) - read top to bottom, do one step at a time

You do NOT need to know coding for this. Copy each command exactly, press Enter, and compare
what you see with "You should see". If it doesn't match, read the "If it fails" line under that step.

Total time: about 45 minutes (most of it is waiting for downloads).

---------------------------------------------------------------------------------------------------
## STEP 0 - What this project is (30 seconds)
A "refund desk" robot. A customer types "I want to return ORD-1001, wrong size". The robot looks the
order up in a database, checks the return rules, and either APPROVES the refund or sends it to a
HUMAN. Everything it does is recorded in a website called Langfuse so you can show it in your video.

---------------------------------------------------------------------------------------------------
## STEP 1 - Put the folder somewhere simple
1. Unzip the folder you were sent.
2. Move it to `D:\Shaalu\refund-agent-capstone` (any simple path with no spaces is fine).
3. Open that folder in File Explorer. You should see `README.md`, `SETUP.md`, `src`, `data`, `eval`...

---------------------------------------------------------------------------------------------------
## STEP 2 - Install Python (skip if `python --version` already shows 3.11, 3.12 or 3.13)
1. Go to https://www.python.org/downloads/ and download Python 3.12.
2. Run the installer. **VERY IMPORTANT: tick the box "Add python.exe to PATH" at the bottom** before clicking Install.
3. Close the installer.

## STEP 3 - Open PowerShell inside the project folder
1. In File Explorer, open the project folder.
2. Click the address bar at the top, type `powershell`, press Enter.
3. A blue/black window opens. This is where you paste every command below.

Check Python works - type:
```
python --version
```
You should see: `Python 3.12.x` (or 3.11 / 3.13).
If it fails ("python is not recognized"): Python was installed without the PATH box ticked. Uninstall it from Windows Settings > Apps, install again, and tick the box this time. Then close and reopen PowerShell.

---------------------------------------------------------------------------------------------------
## STEP 4 - Install Ollama (this runs the AI model on your laptop, free)
1. Go to https://ollama.com/download and download "Ollama for Windows". Install it.
2. After install, Ollama starts in the background (a small llama icon near the clock).
3. In PowerShell, download the model (about 2.5 GB, wait for it to finish):
```
ollama pull qwen3:4b
```
You should see: progress bars, ending with `success`.

4. Also check the list:
```
ollama list
```
You should see `qwen3:4b` in the list.
If it fails ("ollama is not recognized"): close PowerShell, open a new one in the project folder, try again. If still failing, restart the laptop.
If you have a gaming laptop with an NVIDIA GPU, Ollama uses it automatically - nothing to set up.

---------------------------------------------------------------------------------------------------
## STEP 5 - Create your free Langfuse account (this is the "dashboard" for your video)
1. Go to https://cloud.langfuse.com and click Sign up (free "Hobby" plan, no card needed).
2. Create an Organization (any name) and a Project (name it `refund-agent`).
3. Go to the project's **Settings > API Keys** and click **Create new API key**.
4. You'll see 3 things: a Public Key (`pk-lf-...`), a Secret Key (`sk-lf-...`) and a Host/URL.
   **Copy the secret key NOW - it is shown only once.** Keep this tab open.
   Note: if the page address says `us.cloud.langfuse.com`, your host is `https://us.cloud.langfuse.com`; otherwise it is `https://cloud.langfuse.com`.

---------------------------------------------------------------------------------------------------
## STEP 6 - Fill in the settings file
In PowerShell (inside the project folder):
```
copy .env.example .env
notepad .env
```
Notepad opens. Replace the `xxxxxxxx` parts with your keys, so it looks like:
```
OLLAMA_MODEL=qwen3:4b
OLLAMA_BASE_URL=http://localhost:11434
LANGFUSE_PUBLIC_KEY=pk-lf-1234...
LANGFUSE_SECRET_KEY=sk-lf-abcd...
LANGFUSE_HOST=https://cloud.langfuse.com
```
No quotes, no spaces around `=`. Save (Ctrl+S) and close Notepad.
NEVER upload `.env` to GitHub (the `.gitignore` already blocks it).

---------------------------------------------------------------------------------------------------
## STEP 7 - Install the project's libraries (once)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
```
You should see `(.venv)` at the start of the line.
If it fails with "running scripts is disabled": run this once, say Y, then repeat the activate line:
```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
Now install (takes 3-6 minutes, lots of text is normal):
```
pip install -r requirements.txt
```
You should see: `Successfully installed ...` at the end.
**Every time you open a new PowerShell later, run `.venv\Scripts\Activate.ps1` again first.**

---------------------------------------------------------------------------------------------------
## STEP 8 - Create the order database
```
python data/seed_db.py
```
You should see: `Seeded 15 orders into ...orders.db`

---------------------------------------------------------------------------------------------------
## STEP 9 - Quick test WITHOUT the AI (proves the logic works)
```
python -m eval.run_eval --no-llm --no-langfuse
```
You should see a table of 15 rows all saying PASS, then:
```
Decision accuracy : 15/15 = 100%
DB state accuracy : 15/15 = 100%
```
(A few `INFO Starting MCP server` lines are normal - ignore them.)
If it fails: copy the LAST 15 lines of red text and send them to the person who built this.

---------------------------------------------------------------------------------------------------
## STEP 10 - Run the real app with the AI
```
python -m src.app
```
The first answer is slow (30-60 sec) because the model is loading. You should see `Refund desk ready... Langfuse: ON`.
At `Customer>` type these one by one (press Enter after each):
- `Hi, I want to return ORD-1001, the size is wrong.`  -> decision = APPROVED
- `Need a refund for my phone ORD-1003, screen defect` -> decision = ESCALATED (too expensive for auto-approve)
- `ORD-1004 shoes don't fit, refund please` -> decision = ESCALATED (return window over)
Type `exit` to quit.
If it fails with "connection refused": Ollama isn't running. Open the Start menu, search "Ollama", open it, try again.
If `Langfuse: OFF`: your `.env` keys are missing/misspelled (Step 6).

Reset the database any time with `python data/seed_db.py`.

---------------------------------------------------------------------------------------------------
## STEP 11 - Run the full evaluation (this creates your proof)
```
python data/seed_db.py
python -m eval.run_eval
```
Takes ~5-10 minutes. You should see 15 rows and `Decision accuracy : 15/15 = 100%` (14/15 is also ok - see Step 13).
Now open https://cloud.langfuse.com > your project > **Traces**. You will see ~15 traces.
Also open **Datasets > refund-agent-eval > Runs**: your eval run is there with `decision_correct` and `db_state_correct` scores.

## STEP 12 - Take the screenshots (needed for marks)
Save these into the folder `docs\langfuse_traces\` (Windows key + Shift + S to screenshot):
1. `trace_list.png` - the Traces page (shows sessions, latency, tags).
2. `trace_tree.png` - click ONE trace: the tree on the left (extract > lookup > verify > auto_approve/human_escalate > respond), with the tool calls visible.
3. `escalated_vs_approved.png` - the Scores column showing `decision` = approved / escalated.
4. `eval_scores.png` - Datasets > refund-agent-eval > Runs, showing the run with `decision_correct` and `db_state_correct`.
5. `token_usage.png` - open one trace, show tokens + latency numbers.
Also look at the **Sessions** tab: all messages from one run are grouped under one session id.

## STEP 13 - The "failure -> fix" write-up (required, 20 marks)
Open `eval/failure_case.md` and follow it. It has a ready real example (typing `ORD1001` without
the dash makes the robot fail) with the exact fix. Do the BEFORE screenshot, apply the fix, do the AFTER screenshot.

---------------------------------------------------------------------------------------------------
## STEP 14 - Record the 10-minute video
Use Windows Game Bar (Windows key + G > Record) or OBS. Follow `README.md` > "Video script".
Upload to Google Drive > Share > "Anyone with the link" > paste the link into README.md.

## STEP 15 - Upload to GitHub
1. Create a free account at https://github.com, click New repository, name it `<yourname>-agent-capstone`, make it Public.
2. Click "uploading an existing file", drag in everything from the project folder EXCEPT `.venv` and `.env`, then Commit.
3. Put the repo link in your submission.

---------------------------------------------------------------------------------------------------
## Common problems
| What you see | What to do |
|---|---|
| `ModuleNotFoundError` | You forgot `.venv\Scripts\Activate.ps1`, or Step 7 install didn't finish. |
| App is extremely slow | Close games/Chrome tabs; first answer is always slowest. |
| `model not found` | Run `ollama pull qwen3:4b` again. |
| Nothing shows in Langfuse | Check `Langfuse: ON` at app start; wait 30 sec and refresh; check the host matches your region. |
| Anything else | Copy the whole error text and send it to the person who built this. |
