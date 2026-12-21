# Saved runs

Every decision of every run is saved here. Each `.jsonl` file is one run of 14 days (or one day for a trial),
with one line per decision every 4 hours.

## The study

| Folder | What ran | Used for |
| --- | --- | --- |
| `final/` | Thermostat, formula, one AI and four agents, in January (day 16) and April (day 108), 5 repeats for each AI version. Also the easy case in January (`control_*`). | Findings 1 to 5 |
| `discussion/` | Four agents that talk, in January and April, 5 repeats | Findings 1 to 5 |
| `fair/` | Four agents, with and without talking, told what "fair" means, January, 5 repeats | Finding 6 |

Each of these has a `reason_checks.jsonl` file with the tests of the stated reasons, except `fair/`,
which had none.

## Trials, all on day 56, outside the test periods

| Folder | What it was |
| --- | --- |
| `trial_before_history/` | The first one-day trial, before the models were told how the room changed over the last 4 hours |
| `trial_with_history/` | The same day, with the room's last 4 hours added |
| `trial/` | The same day, also with the outdoor temperature before, now and in 4 hours. This is the version used in `final/`. |
| `replies_trial/` | An earlier way of talking, with one round of replies (`earlier_versions/reply_round.py`), replaced by the discussion |
| `discussion_trial/` | The discussion used in `discussion/` |
| `fair_trial/` | The "fair" sentence used in `fair/` |

[PLAN.md](../PLAN.md) has the date and reason for each change.

## What one line holds

| Field | What it is |
| --- | --- |
| `case`, `start_day`, `controller`, `repeat`, `step` | Which run and which decision |
| `now` | The time, the room and outdoor temperature, the setting before |
| `agents` | What A's agent, B's agent and the energy agent asked for |
| `discussion` | The messages between the agents (only in runs where they talk) |
| `answer` | What the coordinator or the one AI decided, its explanation and the form it filled in |
| `given` | The true facts it was given, to check the form against |
| `setting` | The setting sent to the house |
| `happened`, `room_by_hour` | What the house then did, hour by hour |
| `claims` | Each claim on the form, marked true or false |
| `cost` | What the AI calls for this decision cost in dollars |

The thermostat and the formula do not use an AI, so their lines only have the time, the setting and what
happened.
