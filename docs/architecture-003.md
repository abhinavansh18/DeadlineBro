# ADR 003 | A general deadline assistant and post-launch feedback

Proposed. Planning only. No collection, scheduling, retraining or deployment is enabled by this record.

## Product decision

Start with the campus pilot. The shared workflow is forward or type, review, confirm, remind and complete. A useful task needs an action, a time or an explicit unknown, and the user's reminder preference. Keep the existing support for partial tasks, date ranges and no fixed time. Confirm relative dates against the user's local calendar. Never infer a deadline from a meeting date alone.

Subject, batch, venue, project and client are optional context. Ask for a batch only when it changes the available options. Never block a personal or work task on an academic field. A venue never causes a daily follow-up. The current prototype still requires subject completion. Revise that rule before expanding the pilot.

| Example | Expected review |
| --- | --- |
| Submit the lab record by Friday | Resolve Friday for confirmation. Offer a subject if useful |
| Send the revised proposal by 3 PM tomorrow | Show the date, time and time zone. No subject question |
| Renew the permit next week | Confirm the range. Let the user defer the exact date |
| Pay the bill by 12 May | Verify the year. No request for account details |

## Feedback after deployment

Keep the personal task store and shared improvement data separate. Deployment alone must not enable collection. Start disabled. Before enabling the pilot, verify a clear opt-in, permission to share, deletion, retention and isolation for the intended audience. Offer every eligible user the same choice once. Declining or skipping must preserve every reminder feature. Do not backfill earlier corrections.

Proposed prompt after launch

> Help improve DeadlineOS? We can count which fields you fix, such as a date or time. We won't include your message or the values you entered. You can turn this off anytime. [Allow] [Keep private]

For consenting users, record only confirmed changes using allowlisted categories. Include software and model versions, field type and reason. Distinguish a wrong prediction, a missed value present in the text, a detail supplied later and an actual schedule change. When the reason is unknown, leave it unknown. Exclude raw forwards, original and replacement values, names, identifiers from the messaging service, attachments and links. Deduplicate retry events. Keep temporary deletion keys separate from reports. Proposed retention is 30 days for individual feedback, then aggregate and remove linkage. Explain that unlinkable totals cannot be individually reversed. Opt-out stops future collection and deletes attributable feedback without deleting tasks.

## How upgrades work

Counts can identify common mistakes but cannot provide token labels. Use them to prioritize parser fixes and synthetic fixtures. For example, if users frequently correct dates on forwarded messages, add tests for relative dates and year changes. A missing subject supplied from memory is not evidence that the extractor failed. Any future donation of redacted examples needs a separate preview and permission. Never silently train from personal task histories.

Before release compare the candidate and current version on held-out notices for each supported audience. Check whole-task correctness, wrong dates, missed reminders, unnecessary questions and correction rates with denominators. Treat opt-in results as a biased sample. Test that decline, cancellation, retries, withdrawal and task deletion behave as disclosed. Roll back a regression by disabling feedback writes or reverting the model without interrupting the reminder service.
