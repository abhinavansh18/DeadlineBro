# DeadlineBro local simulator

Run python -B bot.py --demo from this directory with Python 3.13. This simulates a single student in memory. Run python -B bot.py without the flag to keep confirmed tasks locally in local.sqlite3. No packages, network or credentials required. This is a terminal simulator. It does not connect to WhatsApp.

## Start with your own words

    Pay electricity bill tomorrow at 6 pm
    yes
    Call dentist
    save
    pending
    update 2
    tomorrow
    10 am
    yes

Use the actual task IDs from pending. Simple everyday tasks need no academic subject, batch or venue. Type add followed by your own title to bypass academic parsing, including while another draft is open. Example: add Send project report tomorrow at 5 pm. This replaces the previous draft. The rule parser recognizes today, tomorrow, next week, day-first dates (DD/MM/YY or DD/MM/YYYY, with YY interpreted as 2000-2099), 12-hour times with AM/PM and 24-hour times with a colon. For "Send client report tomorrow at 6", answer AM, PM, 1, 2 or a phrase like "its 6 pm". The hour is retained if you save before choosing. No timed reminder runs until that choice is made. Other expressions can remain part of the title. Review the displayed date and time before confirming. One task per manual entry, up to 160 title characters. Time zone is IST.

Reply save to confirm the available fields immediately, even while the bot is asking a question. Later skips just one question. No fixed time turns off time follow-ups. Reply edit task, edit subject, edit date or edit time to change a preview. For an existing task use edit 1 time, enter the new value, then yes. Cancel discards the draft. Changing an exact deadline resets its reminder windows. Use update 1 to fill missing details. Academic subjects are suggested only from that local user's history. Corrections stay in the local task and personal preferences. No shared feedback dataset is created.

The product name is DeadlineBro. Existing folder and named volume paths are preserved to avoid losing data. The console accepts pasted message text and has no live WhatsApp transport. The hybrid parser uses the CRF for suggestions and rules for scheduling. The older intent classifier remains offline.

## Try a college notice

Enter one line at a time. The following example assumes the simulator starts after 6 PM IST.

    Complete assignment 2 and submit it next week
    DBMS
    later
    yes
    pending
    /advance 1440
    update 1
    later
    no fixed time
    yes
    /exit

Use the actual ID from pending. A forward starts a draft. Type an answer or a numbered option. Later defers the question. No fixed time permanently resolves only the time question. Use yes after review or save to confirm a partial task. Cancel discards a draft. Structured drafts and two-item previews expire after 15 minutes. They survive restart in persistent mode. A raw notice waiting for a batch selection stays in memory only. Use cancel before switching to an unrelated partial message. Confirmed subject names remain available per student, even after deleting a task.

## Dates and reminders

- Supply one task per line. Dates are day-first with a four-digit year, today, tomorrow or next week. Relative dates use the forwarding date in IST. Always check the preview for older messages.
- Next week means the following Monday through Sunday inclusive. Replace the range before confirmation with date DD/MM/YYYY or use update ID later. By next week needs clarification. Week lists tasks overlapping today and the following six days.
- Starting tomorrow, the first timer check at or after 6 PM IST shows one combined check-in for unfinished details. A range still needs an exact date. No backlog after missed days. Done ID or delete ID stops reminders. Update ID fills gaps. Edit ID followed by a field name corrects it.
- Exact timestamps support 24h and 2h reminder windows. Tasks created less than two hours ahead alert once at the deadline, with a 15-minute grace period. While the console is open, it checks every 15 seconds even without input. Closing it stops the timer. /advance adds minutes until restart. In persistent mode simulated alert history survives clock reset, so prefer --demo for clock experiments.

## How it works

model.py parses fields using rules. The offline naive Bayes experiment learns word frequencies from 240 generated messages. Both it and the keyword baseline scored 8/10 on hand-written intent cases. Neither score measures extraction quality. Unusual wording, unknown subjects and multiple dates need manual review. No real college data was evaluated.

workflow.py holds the temporary draft and its queue of questions. bot.py routes commands and stores confirmed fields in SQLite. The first persistent launch adds details and first_saved columns plus subjects and digest tables in a transaction. Existing date-only rows keep their old no-alert behavior. Back up any populated database while closed before upgrading. For rollback restore the backup with the previous code. Old code cannot interpret incomplete tasks. The database is unencrypted and local user IDs are not authentication. Use fictional data.

## Verification, 18 December 2026

Run python -B -m unittest -v for the original tests and test_workflow.py. The original 20 passed including restart, legacy record preservation, isolation, date boundaries and partial updates. Run python -B evaluate.py for the intent comparison. The CLI smoke test verified the daily digest and isolated demo mode.

## Campus notices

In the terminal paste one notice per line, replacing internal line breaks with spaces. The Python reply method accepts multiline notices directly. Forward a batch lab notice, reply A1, A2 or A3, then check the preview. Type batch to see the stored choice or batch A2 to change it for future forwards. The simulator adds a batches table for persistent runs. Existing tasks do not change. A batch question temporarily holds the original text in memory until answered, cancelled or superseded. Expired answers cannot save tasks.

A supported two-item notice gives numbered previews. Reply save both, save 1 or save 2 within 15 minutes. This confirms the chosen items including any pending fields. Use update ID for missing details. Bare times without AM/PM in lab slots stay pending. A slot such as 11-1pm infers 11 AM. Verify before saving. A weekday or yearless date may remain in the label as a hint. Changed schedules need manual review.

With private fixtures available, run python -B evaluate_campus.py for a local diagnostic. The ignored campus.local.json contains 14 edited excerpts with id, text and expected review notes. Never publish that file. Headers, links and promotional details were removed. The replay uses 18 December 2026 IST as a hypothetical forward date, A2 except A3 on case 6. The original parser produced one partial preview and the bot now produces nine. This measures preview coverage only. The examples informed the rules and are not an independent test set. Multisession lab notices, alternative visit days and multi-date event promotions still need review. These are rules in campus.py, not new trained weights. The first 26 automated tests passed including test_campus.py.


## Local runtime and Docker

Run python -B -m unittest for the application tests. test_runtime.py uses a fake clock and fake delivery failures. A warning during the missing-model test is expected. The offline intent.json holds the existing synthetic classifier counts. Regenerate offline with python -B -c "import json,model,pathlib; pathlib.Path('intent.json').write_text(json.dumps(model.train(),sort_keys=True,indent=2)+chr(10))" and rerun the tests. No CRF is included.

    docker build --network=none -t deadlinebro:local .
    docker run --rm -it --network none --read-only --cap-drop ALL deadlinebro:local

The first build needs the pinned base image. Tests run in a separate build stage. The default command is the in-memory demo. For persistent local use, pick a fresh named volume and run one instance only.

    docker run --rm -it --network none --cap-drop ALL -v deadline-os-data:/data deadlinebro:local python bot.py

The image uses UID 10001. DEADLINE_DB defaults to /data/local.sqlite3 there. Back up the closed SQLite file before changing versions. The schema adds conversations, receipts and outbox. For rollback stop the process, preserve a copy of pending records and use the previous version with the pre-upgrade backup after reconciling newer changes.

runtime.py journals structured drafts and optional owner-scoped event IDs atomically with each mutation. The interactive terminal has no transport IDs. The receipt cache retains responses until manually retired. Use synthetic examples only. The timer rechecks pending notifications and retries OSError with a delay capped at five minutes. Local demo output is not a durable external delivery acknowledgement. A crash after sending but before recording success can duplicate an alert. No multi-worker coordination, external channel or always-on hosting is provided.

## Offline annotation v1

The private example set is not distributed. With that file available, run python -B ml/annotate.py and python -B -m unittest discover -s ml from this folder. The 14 edited notices are development material, never an independent test set. Keep campus.local.json, ml/labels.local.json and ml/tokens.local.jsonl private. The last two contain annotations and derived tokens. They are excluded from Git and the Docker build. No new package or model is required.

Each annotations record has the notice ID, SHA-256 of its UTF-8 text, spans and events. A span stores label, start and exclusive end in Unicode characters. Events store a role followed by zero-based span indices. Shared headings can appear in several events. Preserve original spelling and date uncertainty. A course code is CODE, a course name SUBJECT, an activity ACTIVITY and its ordinal NUMBER. Tag batch codes BATCH and locations VENUE. Use DATE for calendar expressions, START and END for session bounds and CUTOFF for a submission time. Label EOD as a cutoff without assigning an hour.

Each exported token includes a line number and a BIO tag. B begins a span, I continues it and O marks unrelated text. Roles are session, deadline, change, task, alternative and context. Alternatives are choices. Context is supporting information, not a student task. No assignment inherits the subject of an adjacent lab without evidence. Ambiguous links require human review. Structural validation catches broken offsets and references, not incorrect meaning.

On 18 December 2026 the export covered 409 tokens, 93 spans and 28 event records. Keep all variants of one template together when assigning future training and test splits. Do not score on these examples as unseen data.

## Synthetic dataset v1

Run python -B ml/synthetic.py from the project folder to regenerate ml/synthetic-v1 using Python 3.13 and seed 18122026. This replaces the three JSONL files and manifest.json. Run python -B -m unittest discover -s ml for annotation and corpus checks. No installation required.

The export contains 2,000 synthetic notices, 41,024 tokens, 12,126 entity spans and 3,400 event records including alternatives and context. Each JSON line carries text, template, family, split, BIO tokens, character offsets and event links using the annotation v1 schema. Template keys are local to the family. Ten families each contribute 160 training, 20 validation and 20 test rows. Frames 0 through 2 train, frame 3 validates and frame 4 tests. Shared vocabularies and generation logic make the test a wording check only. Do not use template IDs, event labels, gold spans or BIO tags as model features. Use validation for tuning and reserve test for final comparison.

The generator does not read campus messages. Local development excerpts influenced the scenario choices. No synthetic performance number establishes accuracy for unseen college announcements. Roles include contextual information and choices that should not be counted as separate pending tasks. Wording variants include limited Hinglish and common abbreviations. No cancellation-specific class is modeled in this schema. Generated data stays outside the Docker build.

## CRF experiment v1

The native training library stays outside the simulator and Docker build. The local Python 3.13.7 environment is .venv. The pinned Windows training packages are in ml/requirements-training.txt. For a new environment, install them only after approval. Run from the project directory in PowerShell.

    .\.venv\Scripts\python.exe -B ml/crf.py "Tomorrow DSDV IPCC lab internals A2 batch 10:30 to 11:30"
    .\.venv\Scripts\python.exe -B -m unittest discover -s ml
    .\.venv\Scripts\python.exe -B ml/benchmark.py

Run python -B ml/synthetic.py before training or benchmarking in a fresh clone. To retrain, run .\.venv\Scripts\python.exe -B ml/train_crf.py before benchmarking. This overwrites ml/deadline-v1.crfsuite and ml/metrics.json. Preserve copies first if comparing versions. Load trusted native artifacts only. Inference requires python-crfsuite and the local tokenizer but no sklearn import. Training verifies split hashes. The features use words and shapes within two tokens, case, numeric and line flags. The model selects regularization by exact validation entity F1, breaking ties by smaller file size. No test labels are used for fitting. Treat this test as a known benchmark for future iterations.

On 18 December 2026, the saved 75,352-byte model reproduced its synthetic test metrics after reload. Exact spans require the correct type and both boundaries. Synthetic micro F1 was 97.13% compared with 71.93% for assigning the most common training tag per word. All entities matched in 142/200 messages. The edited campus development set yielded 47/93 correct entities out of 76 predictions, 55.62% F1 and zero fully correct messages. The 14 examples are not an independent estimate. These measurements do not assess event grouping or scheduling. Those metrics describe the standalone model, not the hybrid bot.

A warm local CPU benchmark of 1,000 calls over 200 synthetic texts up to 193 characters measured p95 0.342 ms. A separate Windows Python inference process peaked at 17.84 MiB working set after 100 repetitions of the example above, measured via the interpreter PID with host psutil. Excludes training, bot, queues and startup of the environment. Numbers vary by machine.


## Context in the conversation

While the bot asks for a date, today answers that question. Otherwise today lists tasks. Type tomorrow at 6 pm to answer two questions together. Unambiguous new task openers such as Pay or Call replace an unfinished draft. Use add TITLE to force that switch. Use edit 1 to reopen task 1 and reply with a new time.

Weekdays use the next matching date including today. Supported examples include this Saturday, tmrw, day after tomorrow, in 3 days and 3 days from now. Evening stays a hint. For a forward-looking Hinglish instruction, kal is proposed as tomorrow and 5 baje prompts for AM or PM. Confirm the preview because these are rules and the original message might be older. Repeating schedules are unsupported.

Try Tomorrow call Mom at 9 am and pick up keys at 3 pm. A leading shared day and one explicit time per clause can produce two to eight previews. Use save all, both for two, or one item number. Remind me in 30 minutes to call Mom produces a one-shot alarm based on receipt time. Confirm before it expires. The local timer must be running and skips alarms 15 minutes or more overdue. No external notifications are sent. Earlier saved tasks are unchanged.


## Beta 3 portable inference

The native CRF is the training checkpoint. ml/export_crf.py verifies its digest and exports learned transition and feature weights to ml/weights.json. hybrid.py performs Viterbi decoding with the same tokenizer and feature code. When retraining, review the printed digest before changing DIGEST and rebuilding. The exported weights have limited precision. Compare predictions with native inference before each release. For this release tags matched on 2,000 generated notices and 14 edited local examples. That verifies portability, not accuracy.

Run python -B -m unittest to include app and ML tests. The Docker test stage runs app tests only. Type engine to see model status. Rules own dates, decisions and reminders. The model can fill gaps in single academic task previews. Tasks change only after confirmation.
