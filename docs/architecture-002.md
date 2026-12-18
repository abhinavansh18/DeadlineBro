# ADR 002 | A portable first deployment

Proposed 18 December 2026. Planning only. Extends [ADR 001](architecture-001.md). No hosting provider, spending, channel integration or launch is approved here.

## Decision

Keep one Python codebase and build one versioned CPU-only application image. Bundle the approved inference artifact with the application. Run training separately and offline. No web UI, model server, message broker or GPU dependency for the pilot. Keep a rules-only mode. Use the same core in the local simulator and deployed runtime.

The local simulator currently keeps drafts in memory and polls reminders only after input. Both behaviors would fail across a restart or during a quiet evening. A deployable version must pass both failure tests before a pilot.

## Hosting trade-offs

| Shape | Operating requirements | Decision |
| --- | --- | --- |
| One always-running instance with SQLite | Persistent local disk, one writer, one replica, tested backups, no overlap during replacement | Simplest pilot when these guarantees exist |
| Same image with external PostgreSQL | Database credentials, migrations, connection limits and a separate reliable timer if compute sleeps | Use for ephemeral disks or multiple replicas. Test the repository implementation first |
| Independent inference service | Separate release, monitoring, network round trips and timeout handling | Defer until profiling shows a bottleneck |

A sleeping instance cannot guarantee 6 PM reminders. Never store the only database in a disposable container filesystem. Verify storage, scheduling, uptime and cost before selecting a host. Free operation is a preference, not a verified guarantee.

## Boundaries

- Transport validates the incoming request and provides a trusted event ID, student key, receipt timestamp and text. Keep credentials and transport objects out of the domain. Use synthetic identities in tests.
- The conversation service receives a student-scoped snapshot and returns changes and response intents. Extraction runs in process without network calls or database writes. Pass the clock explicitly. Load the approved model once at startup, never train while importing application modules.
- A repository owns transactions, schema versions and student isolation. Persist minimal structured pending choices with expiry and revision, not full chat transcripts. Discard expired state and request a fresh forward when a draft cannot be reconstructed. Use UTC timestamps internally and IST for the current calendar rules. Keep date-only values as dates.
- The timer runs independently of new input. Start with one timer in the always-running process. Use the same due-work routine for a future scheduled invocation. Never run a separate timer per web worker without coordination.

## Failure handling

1. In one transaction, enforce unique incoming event IDs, validate the draft revision, apply confirmed changes and record pending replies. A retry cannot confirm twice. Serialize simultaneous updates per student. Return success only after commit.
2. Record reminder jobs with unique keys for student, task, schedule revision and reminder window. Daily check-ins use student and local calendar date. Recheck completion and revision before dispatch. Rescheduling invalidates stale jobs.
3. Use a persistent outbox, a table of pending sends. Claim work with an expiring lease, retry transient failures with bounded delay and record permanent failures. On restart resume eligible work, skip obsolete windows and avoid sending missed daily digests in bulk. A crash after external acceptance can still duplicate delivery. Reconcile uncertain sends before retrying when possible.
4. If storage fails, do not claim a task was saved. If the optional model is unavailable, mark the service degraded and use the tested rules. Never infer missing dates just to create a reminder.

## Packaging and operations

- Pin runtime dependencies and test a clean build. Copy only runtime modules and a trusted model manifest and artifact into the image. Exclude local databases, training data, campus excerpts, .env files and test outputs from the build context. Git ignores alone are insufficient.
- Keep settings outside code. Validate storage configuration, time zone and model mode at startup. Inject secrets at runtime. Run as an unprivileged user. Keep logs free of message text, names, identifiers and credentials.
- Expose process liveness separately from readiness for database access, compatible schema and usable extraction mode. Track latency, fallback count, oldest pending send and last successful timer tick. A healthy request handler alone cannot prove reminders are working.
- On termination stop accepting work, finish or release claimed jobs and close storage. Keep the last known working image and database backup. Prefer additive migrations compatible with the previous release.

## Local verification before any hosting decision

| Failure exercise | Acceptance criterion |
| --- | --- |
| Restart between preview and confirmation | The same student can resume an unexpired structured draft. An expired one cannot save |
| Replay an incoming confirmation twice | One task mutation and one pending response |
| Advance a fake clock through 18:00 IST with no input | One combined check-in per eligible student, including after a restart |
| Change the deadline or finish a task while work is queued | Old reminder does not send |
| Terminate the process after commit but before sending | Pending work is recoverable without recreating the task |
| Start without a model or network | Rules-only extraction works with an observable fallback |
| Restore a backup and run the previous version | Confirmed tasks, preferences and reminder history are intact |

## Migration and rollback

First isolate transport, time and storage behind small interfaces while retaining the current local tests. Then add durable drafts and outbox tables and replay the failure exercises using a fake sender. Build and inspect the runtime image locally before choosing a provider. No external accounts are needed for these checks.

For rollback pause delivery, preserve pending work, start the last compatible image and verify readiness before resuming. Disable the model independently if extraction regresses. Restore a backup only if required after checking for newer writes and reconciling pending sends. Do not roll back to the current simulator with live work queued.
