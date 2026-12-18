# ADR 001 | Local academic event extraction

Proposed 18 December 2026. Planning only. Decision pending review.

## Goal and constraints

A student forwards text once and sees the right activities for their batch, with enough evidence to correct a mistake. Preserve confirmation, partial tasks, daily follow-ups and existing reminders. No web UI, external inference, automatic enrollment or live messaging in this phase. Design for one local process, one message at a time, at most 4096 characters. Actual campus traffic is unknown. Prefer an unanswered question over a wrong batch or deadline.

## Current path and evidence

Bot.reply opens a SQLite transaction. Bot.handle routes commands, loads the student's subjects and batch, calls campus_cards or extract, then stores a temporary Draft or review in memory. Bot.save writes confirmed details to SQLite. Bot.reminders checks the clock on interaction. Restart loses drafts but preserves confirmed rows.

The 26 tests passed. Nine of 14 edited notices produced previews. This measures coverage only. The examples influenced the rules. The generic classifier changes wording only. lab_card treats repeated A2 rows as a conflict even under different headings. The two-card branch is special-cased. Some time ranges exist only in task labels. Changing the classifier alone cannot fix those failures.

## Options

| Option | Coupling and operation | Failure and recovery |
| --- | --- | --- |
| Extend current rules | No training or dependency cost. Each new exception mixes parsing, routing and formatting. | Easy to revert a rule but overlapping patterns can regress unrelated messages. |
| Modular hybrid in the same process (recommended) | Separate text recognition, grouping and conversation. Adds annotations, evaluation and optionally one local model artifact. | Run rules alone if weights are missing or incompatible. Show unresolved conflicts. Independently replay each stage. |
| Dedicated inference service | Independent model releases, plus a second process, API versioning and monitoring. | Timeouts require retries and fallback. Revisit only if measured workload or isolation warrants it. |

## Interfaces and ownership

1. The local adapter accepts text and trusted receive time. Route commands and answers first. Keep line breaks and character offsets. Pass only text to recognition, never student identifiers.
2. Rules and an optional linear-chain CRF each emit Span(kind, start, end, source). Use half-open character offsets. Identify courses, activities, batches, date expressions, times and venues. Use BIO tags where B starts a span, I continues it and O is outside. Retain original wording for review in memory. Reject invalid offsets.
3. A deterministic resolver groups lines by activity heading, then batch within that activity. Return a list of EventCandidate objects with activity, subject, batch, venue, date role, date precision, date range, start, end, cutoff, source offsets and unresolved questions. Keep alternatives distinct from multiple required tasks. Stop and clarify conflicting scopes. Never silently combine times across headings.
4. Normalize calendar expressions in IST. Anchor relative words to receipt, display the resolved date and allow correction. A forwarding timestamp cannot establish when a professor wrote a message. Preserve ambiguous AM/PM and yearless dates as questions. A closed event or stale announcement must not silently generate a future reminder.
5. Conversation owns per-user batch filtering after grouping. Include unscoped tasks separately. Ask for an unknown batch once. Preview every selected item. Allow selection by item, save both or cancel. Confirmed edits and cancellations must identify the previous task. Never mutate on model output alone.
6. SQLite owns batch preferences, subjects, confirmed tasks and reminder history. Keep candidate IDs and evidence in temporary drafts with 15-minute expiry. Persist only selected structured fields. Keep the current two-item UI until support for longer lists is tested. For a longer list, request a selection instead of dropping items.
7. Reminders use a confirmed submission cutoff or event start, never an event end by default. Unknown values remain eligible for the 6 PM check-in. No fixed time suppresses time questions. Countdown windows remain 24h and 2h. Local checks require interaction.

## Worked example and acceptance test

In the Multisim notice, split practice from test before reading batch rows. A2 gets practice 10:30 to 12:00 and test 14:15 to 15:45. A1 gets practice 09:00 to 10:30 and test 12:45 to 14:15. The text 12/01/26 appears historical against the replay date. Ask whether it applies to both sessions and verify the year before scheduling.

Replay with headings reordered, missing line breaks, repeated times, an absent batch and a date attached to only one heading. Assert no cross-batch leakage, no fabricated time, and no write before confirmation. If flattening removes the evidence for grouping, ask for clarification.

## ML experiment and release criteria

- Use only permitted, de-identified local material. Keep the existing 14 examples as development cases. No raw chat exports in Git or third-party tools. Do not train on student confirmations automatically.
- Freeze fresh labeled notices before tuning. Group near-duplicates, template variants and all rows from one forward in the same partition. Keep synthetic variations in training only. Record dataset version, label guide, split IDs, feature version, seed, dependency versions and model digest. Load only trusted local artifacts.
- First compare the current rules with grouped rules. Then compare grouped rules against the same resolver with CRF spans. Keep intent classification advisory. A CRF labels spans and does not determine which lab a time belongs to.
- Count exact event matches by activity, batch, date role, normalized date and times, including expected unknowns. Report precision, recall and F1 with raw counts, wrong-batch assignments, invented dates, clarification rate and span F1. Break down by repeated slots, mixed tasks, past dates, cancellations, absent times and unrelated text.
- Proposed local budget is p95 below 100 ms for warm extraction on this machine, excluding interaction and training. Measure startup separately. Enable ML only if held-out event F1 improves over grouped rules, with no observed wrong-batch or invented-deadline regressions and no safety fixture failures. If data is too sparse, report counts and keep rules active.

## Sequence and rollback

1. Add failing resolver fixtures for the Multisim case. Introduce candidates behind an adapter for existing previews. Leave SQLite unchanged.
2. Compare old and proposed results offline. Run the full suite and cancellation, restart and duplicate-save checks. Add structured metadata only after legacy rows can be read and round-tripped.
3. Evaluate CRF in offline comparison mode. Choose rules or hybrid through one extraction setting. Never send a second reply from comparison mode.
4. Roll back by choosing the old parser and discarding unconfirmed previews. Preserve confirmed tasks and reminder IDs. Before a future schema migration, back up the closed database and test restore on a copy.

Open product choice: academic activities only for the first benchmark, or include public events with separate registration and event dates? Recommendation is academic activities first, with public announcements retained as safety tests against false deadlines.

## Deployment constraints

[ADR 002](architecture-002.md) extends this plan beyond the simulator. Keep the extraction engine independently testable but package it with the application. Production requires durable conversation state and a timer independent of user input. The current simulator does not provide either guarantee.
