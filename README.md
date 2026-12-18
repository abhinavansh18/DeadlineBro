# DeadlineBro

**v0.1.0-beta.1** · Local preview · Python 3.13

Type a task or paste a notice, confirm the details and get reminders in your terminal. If you only know part of the deadline, save what you have and fill in the rest later.

This beta is a single-user simulator. It has no live WhatsApp connection or hosted service. Keep it open for alerts. Times use India Standard Time.

## Try it in a minute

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

Check each preview. Parsing uses rules and can miss dates, especially in older forwarded notices. Repeating schedules are unsupported. Timed deadlines have 24-hour and 2-hour reminder windows. A task added inside the final two hours alerts at its due time instead. Incomplete tasks get a combined check-in from the next day at 6 PM. Alerts can be missed when the program is closed.

Persistent mode stores unencrypted data on your computer. Use fictional examples on shared devices. Personal inputs are not sent for training. Please use made-up examples in public bug reports.

## Development

~~~sh
python -B -m unittest
python -B -m unittest discover -s ml
docker build -t deadlinebro:local .
docker run --rm -it --network none --read-only --cap-drop ALL deadlinebro:local
~~~

The Docker build runs the app tests. The optional CRF experiment is separate from the running bot. See the [local guide](docs/local-guide.md) for storage, synthetic data generation and model evaluation. Private campus examples are excluded.

## Beta feedback

Open an [issue](https://github.com/abhinavansh18/DeadlineBro/issues) with a fictional conversation, what you expected, and what happened.
