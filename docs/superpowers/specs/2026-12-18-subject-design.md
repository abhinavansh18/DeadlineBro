# Completing partial deadlines

Keep the forward-first workflow. No onboarding or guessed fields. Ask immediately for each missing detail, one at a time. Keep known answers. Offer numbered choices in the local simulator as a stand-in for taps, plus typed input. Offer previously confirmed subjects for that student and explicit dates for today and tomorrow. Ask for a task label if only the subject or date is known. Unrelated text, conflicting dates and invalid values must not silently create tasks.

## Saving and resuming

Offer Later on every missing field. Unknown time and No fixed time are different. Only the latter completes the time question permanently. Show a summary and require yes to save even a partial task. Unsaved drafts expire after 15 minutes or cancellation. Saved partial tasks persist across restarts with a stable ID. Show them in pending and support update ID at any time. Confirm edits before changing saved fields. Keep commands available.

## Proposed daily schedule

At 6 PM IST starting the next calendar day, show one combined check-in per student listing incomplete tasks and missing fields. In the simulator check on input or clock advance. Record the last check-in day in SQLite to avoid repeat notifications after restart. Skip missed days without sending a backlog. Stop asking for completed, deleted or fully specified tasks. Keep unfinished tasks visible even after their date passes. Never invent a time to schedule an alert.

## Local design and checks

Store partial fields separately from the existing confirmed deadline rows or migrate them transactionally while preserving IDs. Avoid parsing unknown dates as datetimes. Prefer a single task identity through edits. Schedule existing 24h and 2h reminders only once an exact future timestamp is known. Test missing fields, later, explicit date-only tasks, confirmation, daily boundaries, restart, student isolation and transitions to complete. No live messages or external services.

## Next week

Use the Monday strictly after the forwarding date in IST through the following Sunday inclusive. Preview both dates for confirmation because the original message may be older. Store both dates once confirmed. Do not move the window when reopening a saved task. Offer a specific date instead. Treat "by next week" as ambiguous and ask for clarification. Never use Sunday as an inferred due date. Include unresolved windows in the daily check-in and flag a window starting tomorrow in that check-in. No countdown until an exact date and time are supplied.
