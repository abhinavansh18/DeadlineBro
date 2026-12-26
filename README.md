# DeadlineBro

**v0.1.0-beta.4** - Local preview - Python 3.13

Type a task or paste a notice, confirm the details and get reminders in your terminal. If you only know part of the deadline, save what you have and fill in the rest later.

This beta is a single-user simulator. It has no live WhatsApp connection or hosted service. Keep it open for alerts. Times use India Standard Time.

## Can you break DeadlineBro?

**[Download the single-file challenge](https://github.com/abhinavansh18/DeadlineBro/releases/download/v0.1.0-beta.4/DeadlineBro.pyz)** - [Share a public result](https://github.com/abhinavansh18/DeadlineBro/issues/new?template=beta.md)

1. With Python 3.13 installed, open a terminal in the download folder. No Git, Docker, account or extra packages needed to play.
2. Run `python DeadlineBro.pyz` (Windows also supports `py DeadlineBro.pyz`, macOS/Linux commonly use `python3 DeadlineBro.pyz`).
3. Watch eight examples, then type a made-up task in your own words. Try correcting the bot. Type `/finish` and choose a rating.
4. Review the printed report. DM it to the LinkedIn post author or [open a public GitHub issue](https://github.com/abhinavansh18/DeadlineBro/issues/new?template=beta.md). A GitHub account is needed to post an issue. Tell me what you expected and what happened, using fictional details.

The eight checks use a fixed date. Your round uses current IST and checks reminders on input. Use /advance 5 to simulate five minutes or the full simulator for idle checks. The report contains the challenge version, engine status, OS family, Python version, built-in results and your rating. Your typed conversation is excluded. Nothing uploads automatically. The first run writes `deadlinebro-report.txt` in the current folder. On repeat runs copy the new terminal report because existing files are preserved.

From a source checkout, use `python challenge.py` or rebuild the downloadable file with `python build_challenge.py`. Add `--checks-only` to the challenge command for a noninteractive run.

## Work, home and personal deadlines

| Try typing | What to check |
| --- | --- |
| Send client quote by EOD | Pick your own end-of-day time |
| Renew home insurance by 5 January | Check the proposed year before saving |
| Submit invoice by 2027-12-28 | ISO dates work as well as day-first dates |
| Book lab test tomorrow at 8 am | No class or subject prompt |
| Prepare AI project proposal Monday at 4 pm | The full task title stays visible |

For everyday tasks, the bot suggests the next occurrence of a day and month without a year, including today. EOD without a date means today. Dates and times use IST. Type add followed by your task to bypass academic detection.

## Test the hybrid bot

Academic reminders also recognize noon. Try "Submit DBMS assignment tomorrow at noon" and confirm the preview.

In the source version, "Send client proposal tomorrow at noon" previews 12:00 IST and waits for confirmation. "By noon", "at midday" and "by midday" work too.

In the source version, try "Pay rent by 6 Saturday". The bot asks you to choose AM or PM before confirming.

Type `engine` to check that the trained CRF model loaded. Try this fictional notice.

~~~text
Submit ECE302 worksheet 2 by tomorrow at 5 pm
yes
pending
~~~

The model suggests the course and worksheet. Rules calculate the deadline and ask you to confirm. Type `edit subject` before confirming to correct a guess. Personal tasks retain your wording. Batch notices and multi-task scheduling use dedicated rules. If the weights are missing or invalid the bot reports rules-only fallback. The first built-in check requires the CRF.

## Try the full local simulator

Run these commands with Python 3.13 and Git installed. The simulator needs no additional Python packages.

~~~sh
git clone https://github.com/abhinavansh18/DeadlineBro.git
cd DeadlineBro
python -B bot.py --demo
~~~

Enter one line at a time.

~~~text
Send project report tomorrow at 6
pm
yes
Call dentist
save
pending
Remind me in 5 minutes to stretch
yes
/advance 5
~~~

Use /exit to quit. Demo data disappears on exit. Run python -B bot.py without --demo for persistent local storage. Use demo mode for clock experiments.

## Everyday commands

| Input | What happens |
| --- | --- |
| add Pick up keys | Start a new task with your own wording |
| yes / save | Confirm a reviewed task / accept partial details |
| pending / today / week | List unfinished tasks |
| update 2 | Fill gaps in task 2 |
| edit 2 time | Change the time, then confirm |
| done 2 / delete 2 | Complete or remove a task |
| cancel | Discard the current preview |
| help | Show available commands |

## Limits and privacy

Check each preview. Parsing can miss dates, especially in older forwarded notices. Repeating schedules are unsupported. Timed deadlines have 24-hour and 2-hour reminder windows. A task added inside the final two hours alerts at its due time instead. Incomplete tasks get a combined check-in from the next day at 6 PM. Alerts can be missed when the program is closed.

Persistent mode stores unencrypted data on your computer. Use fictional examples on shared devices. Personal inputs are not sent for training. Please use made-up examples in public bug reports.

## Development

~~~sh
python -B -m unittest
python -B -m unittest discover -s ml
docker build -t deadlinebro:local .
docker run --rm -it --network none --read-only --cap-drop ALL deadlinebro:local
~~~

The Docker build runs the app tests. The same portable model is included in the simulator, container and challenge. See the [local guide](docs/local-guide.md) for storage, synthetic data generation and model evaluation. Private campus examples are excluded.

## Beta feedback

Open an [issue](https://github.com/abhinavansh18/DeadlineBro/issues) with a fictional conversation, what you expected, and what happened.
