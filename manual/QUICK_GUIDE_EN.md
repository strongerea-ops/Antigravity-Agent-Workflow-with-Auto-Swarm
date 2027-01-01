# Quick Guide — Start Using Your AI Team in 3 Minutes (English)

> **Thai Version (คู่มือฉบับย่อภาษาไทย):** [QUICK_GUIDE_TH.md](./QUICK_GUIDE_TH.md)  
> **Need full technical details later?** See the complete [MANUAL_EN.md](./MANUAL_EN.md).

## What Is This? (In 3 Sentences)

Think of this kit as **house rules and a safety net** for your AI assistant in **Antigravity**.  
Instead of rushing in and changing your files without asking, the AI will **explain its plan in plain words, wait for your click to approve, save a backup copy first, and test its work before finishing**.  
You do **not** need to be a programmer — just talk normally and click the menus it shows you.

---

## 1. Get Started in 3 Easy Steps

1. **Open your project folder in Antigravity and pick a `Neon`-tier (or higher) main chat model.**  
   *(If you haven't installed the workflow yet, paste the 1-minute install message from the project page into chat. Choosing **`Gemini Neon`**, **`Orchestrator (Neon)`**, or **`Gemini Carbon`** keeps clickable `ask_question` and `/approve` menus reliable; once your plan is approved, you can run **`/handoff`** and switch a new chat window to **`Gemini Helium`** for faster, lower-cost implementation — see [MANUAL_EN.md](./MANUAL_EN.md) Section 3.C.)*
2. **Answer the 1-time Welcome Menu.**  
   When you start your first chat, the AI will show a clickable menu asking:
   - **Language:** What language you want it to speak and write notes in.
   - **Type of Work:** *Coding*, *Visual & Video*, *Docs & Data*, or *All-in-One*.
   - **Change History (`.diff`):** Whether to save before-and-after change notes.
   - **Automation Level:**
     - **`Minimal`** — Best for **beginners**, short tasks, and saving quota (simple step-by-step, no extra background helpers).
     - **`Balanced`** *(Recommended)* — Great for everyday projects (helps investigate tough bugs and retry fixes automatically).
     - **`Full`** — For big projects (`11+` files) that benefit from multiple AI helpers working in parallel.
3. **Tell the AI what you want to do.**  
   Write in plain everyday language (or pick a shortcut below). If you're not sure how to start, type **`/grill-me`** and press `Enter` — the AI will ask simple questions one by one to shape your idea.

---

## 2. How a Normal Work Session Feels (4 Safe Steps)

Every time you ask for changes, the AI follows the same calm, predictable routine:

1. **You share your goal** — e.g., *"Add a dark mode toggle"* or *"Summarize this sales spreadsheet."*
2. **AI shows a simple plan & asks to Approve** — Nothing is changed until you click **Approve**.
3. **AI saves a Backup, then makes the change** — A safety copy of your original files is stored in `backup/` (kept for `30` days), so your work is protected.
4. **AI checks its work & summarizes** — It runs real checks and tells you in 3 short parts: **what happened**, **what changed**, and **what to do next**.

---

## 3. The 7 Shortcuts You'll Actually Use

You don't need to memorize commands — the AI shows clickable menus whenever a decision comes up. Still, these **7 shortcuts** cover ~90% of daily use:

| What You Want | What to Type (or Click) | What Happens |
|---|---|---|
| Make a change safely from start to finish | `/vibe <your goal>` | Plans → asks you to click Approve → backs up → edits → checks |
| See a plan only (do **not** touch files yet) | `/design <topic>` | Writes a clear step-by-step plan without changing anything |
| Get a short, jargon-free explanation | `/concept <question>` | Answers in `3–5` plain bullets (already the default for Q&A) |
| See full technical details | `/more-detail` | Shows exact files, lines, and command outputs |
| Find out why something is broken | `/debug <problem>` | Investigates step-by-step and stops to consult you if stuck after `3` tries |
| Chat is getting long — move to a fresh window | `/handoff` *(clickable menu)* | Packs a handover note + copy-paste starter message for a new chat |
| Chat is getting long — stay in this window | `/compact` *(type + press `Enter`)* | Shrinks older messages so you can keep going in the same chat |

> **Tip:** Workflow shortcuts like `/vibe` or `/handoff` run right away when you click them. Built-in Antigravity commands like `/compact`, `/plan`, or `/grill-me` must be typed in the chat box and sent with `Enter`.

---

## 4. Meet Your 5 AI Helpers (Behind the Scenes)

You only talk to the chat as usual — behind the scenes, the workflow organizes work across 5 clear roles:

- **Lead (`@lead`):** Your main point of contact — greets you, shows approval menus, and wraps up results.
- **Researcher (`@researcher`):** Looks up files and information quickly *(read-only — never edits files)*.
- **Planner (`@planner`):** Turns messy ideas into clean, step-by-step plans.
- **Builder (`@builder`):** Saves a backup and actually makes the approved edits.
- **Verifier (`@verifier`):** Independently tests and checks the finished work *(read-only — never hides mistakes)*.

---

## 5. Long-Chat Traffic Light & Live Side Panel

Very long chats can make any AI slow or forgetful. This workflow watches your chat's memory automatically like a **traffic light** (using zero AI quota):

| Color | Meaning | What You Should Do |
|---|---|---|
| 🟢 **Green (Normal)** | Plenty of room (`< 45%`) | Keep chatting as usual. |
| 🟡 **Yellow (Warning)** | Getting full (`≥ 45%`) | Finish your current step and get ready to switch chats soon. |
| 🟠 **Orange (High)** | Nearly full (`≥ 60%`) | Click **`/handoff`** (new clean chat) or type **`/compact`** + `Enter`. |
| 🔴 **Red (Critical)** | Almost at limit (`≥ 80%`) | Pause big requests and click **`/handoff`** right away. |

**Want a live visual gauge in the side pane?** *(Optional — requires Node.js)*
1. Run once in your project folder: `python .agents/scripts/workflow_ops.py install-context-plugin`
2. Restart Antigravity once.
3. Open the **`Context Memory Usage`** tab in the side pane to see live pie charts for **5-category Context Memory** (switchable ring color + synced TH/EN UI language) and compact **Model Quota** (with color-coded reset countdowns).

---

## 6. Everyday FAQ (Plain-English Answers)

- **Can this break or delete my existing files?**  
  No. Before editing important files, the AI saves a copy in `backup/` and asks for your approval. Dangerous reset/delete commands and automatic deletion of your `artifacts/` notes are blocked automatically.
- **How do I undo a change I don't like?**  
  Ask the AI to roll back, or preview a restore with `python .agents/scripts/workflow_ops.py rollback --backup "<folder>"` (add `--apply` to restore).
- **Do I need to know how to code?**  
  Not at all. Pick the **Docs & Data**, **Visual & Video**, or **All-in-One** profile during setup and speak in normal language.
- **Why does the AI keep asking me to click Approve?**  
  So you always stay in control — nothing important changes behind your back.
- **What if the AI gets stuck fixing a problem?**  
  It won't loop forever. After `3` unsuccessful tries, it stops, explains what blocked it, and offers a menu (including Antigravity's deeper `/boost` mode) so you can decide the next step together.
- **Where should I drop my own external reference files (screenshots, specs, notes)?**  
  Put them in the **`Ref/`** folder (classified as **low-priority data** — agents never auto-scan or overwrite it, and only read files there when you explicitly ask; never store passwords or recovery codes inside `Ref/`). See the full **Workflow Folders & Data Guide** in [MANUAL_EN.md](./MANUAL_EN.md) for what every folder stores.
- **How do I upgrade to a newer version safely?**  
  Run the installer with `--upgrade` (e.g., `irm https://raw.githubusercontent.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm/main/install.py | python - --upgrade` on Windows, or `curl -fsSL ... | python3 - --upgrade` on Mac/Linux). It automatically backs up your old files, updates the workflow engine & guides, keeps your project details, saved language/profile, `artifacts/`, and `Ref/` intact, and if any `{{PLACEHOLDER}}` blanks remain after upgrading, your next Antigravity chat automatically opens a clickable menu guiding you on entering the required values.

---

## 7. Who Is This For? (Quick Field Tips)

You don't need the exact same setup for every line of work. Pick the profile that matches your job:

- **Beginners & Non-Technical Users:** Start with the **`Minimal`** preset and talk in plain language — no commands to memorize.
- **Developers (`Coding`):** Use **`Balanced`**, add your real test/lint commands, and keep `.diff` saving on so every edit is easy to review.
- **Visual & Video Creators (`Visual & Video`):** Keep active scripts/scenes in `scenes/` and `assets/` (with optional external moodboards in read-only `Ref/` on demand) so the AI keeps continuity consistent.
- **Docs & Data Analysts (`Docs & Data Analysis`):** Put raw datasets in `data/`, export verified reports to `output/` (with optional external specs in read-only `Ref/`), and let Python verify all important numbers.
- **Teams & Big Projects (`All-in-one`):** Turn on **`Full`** and add the side-pane memory gauge so long projects stay organized.
- **Built-in Smart Helpers (`v1.18.0`):** Ask the AI to run `suggest-tools --task "<goal>" --check-env` (recommends the best tools for your job), `learn recall --query "<issue>"` (recalls past proven fixes & avoids dead ends read-only), `check-command "<cmd>"` (explains command risks before running; new Git branches ask at runtime), `audit-diff` (AST-backed anti-quick-fix gate), or `/bug-hunt` + `bug` (tracks defects cleanly to `0`).

For recommended tools, bonus skills, and planning tips for each field, see [CAPABILITIES_GUIDE_EN.md](./CAPABILITIES_GUIDE_EN.md).

---

## Want to Go Deeper?

When you're ready to customize agents, add custom rules, inspect all `30` project settings, or learn advanced CLI tools, open the full manual:

- **Full System Manual (English):** [MANUAL_EN.md](./MANUAL_EN.md)
- **Full System Manual (Thai / ภาษาไทย):** [MANUAL_TH.md](./MANUAL_TH.md)
- **Quick Reference Rules:** [AGENTS.md](../AGENTS.md)
