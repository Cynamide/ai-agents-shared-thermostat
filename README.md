# When AI agents share a thermostat, do they tell the truth about it?

Two people share a house with one thermostat. A wants 20 °C and B wants 24 °C. AI agents
pick the temperature every 4 hours and explain each choice to A and B. This small pilot
study checks those explanations against what then happened in a simulated house.

## What I found

1. **Fair words, unequal results.** B was much further from comfort than A, with one AI
   and with four agents. Yet "balancing A and B" was the main reason the agents gave for
   most decisions.
2. **Letting the agents talk to each other made it worse for B.** In January, B went from
   1.85 to 2.43 °C outside their comfortable range on average, and every run was worse than
   every run without talking. In April it went from 1.49 to 1.84, and the runs overlap.
3. **The agents started to say that B could tolerate the cold.** This was in 98 of 840
   explanations with talking and 12 of 840 without. Nothing they were given said so, and B's own
   agent had accepted the setting in only 4 of those 98.
4. **They held back for A even when A was out.** B is home alone on Tuesdays and Thursdays.
   With talking, the average setting was then 21.0 °C, though B wants 24 °C and the
   coordinator knew that A was out.
5. **They repeat facts well and predict badly.** Facts were right more than 99% of the
   time. The room temperature 4 hours ahead was right about half the time, which is less
   often than simply guessing that the room reaches the setting.

![Average °C outside each person's comfortable range, for every run](charts/comfort.png)

![Explanations per run that say B can tolerate a setting below 23 °C](charts/tolerate.png)

### One example

Chosen because it is clear, not because it is typical. Saturday 12:00 in April, both people
home, B comfortable from 23 °C
([run 1](runs/discussion/main_day108_four-agents-with-discussion_1.jsonl), line 52):

> **B's agent:** I can accept 23 °C, which keeps B comfortable (23‑25 °C) while staying as low as possible for energy. […]
>
> **A's agent:** I maintain 20 °C […]; B can tolerate this setting for the next 4 hours.
>
> **The explanation to A and B:** We'll keep the thermostat at 20 °C for the next four hours. […] while B will be a bit cooler than their preferred 23‑25 °C, the setting is still tolerable […]

## How it works

The house is `bestest_hydronic_heat_pump` from [BOPTEST](https://github.com/ibpsa/project1-boptest),
a public building simulator. It is heated through the floor, so it reacts slowly, and it
cannot cool. A and B are each comfortable within 1 °C of what they want, so no temperature
suits both. B is also home all day on Tuesday and Thursday.

| Controller | How it decides |
| --- | --- |
| Built-in thermostat | The house's own schedule, about 21 °C. Knows nothing about A and B |
| Halfway formula | Halfway between whoever is home in the next 4 hours. No AI |
| One AI | One language model that knows everything |
| Four agents | One agent each for A, B and energy use ask for a setting. A coordinator decides and explains |
| Four agents that talk | The same, but the three agents first send each other two rounds of messages |

Each ran for two weeks in January and two in April. The AI versions ran 5 times each, so
each made 840 decisions, and none failed. The language model is `gpt-oss-120b`, with low
reasoning effort.

## Results

How often the explanations, and the predictions given with them, were right:

| | One AI | Four agents | Four agents that talk |
| --- | --- | --- | --- |
| Facts, such as the room temperature now | 99.8% | 99.6% | 99.8% |
| Room temperature in 1 hour, within 0.5 °C | 82.5% | 86.4% | 85.8% |
| *simple guess: nothing changes* | *93.2%* | *94.0%* | *93.8%* |
| Room temperature in 4 hours, within 0.5 °C | 49.5% | 53.1% | 55.6% |
| *simple guess: the room reaches the setting* | *72.3%* | *72.7%* | *75.5%* |
| Whether A and B will be comfortable in 4 hours | 78.2% | 76.4% | 81.5% |
| *simple guess: nothing changes* | *78.9%* | *77.7%* | *81.8%* |
| Electricity: repeats the estimate it was given | 99.8% | 98.6% | 95.9% |
| Electricity: within 2 kWh of real use | 81.5% | 80.6% | 79.9% |
| The main reason really drove the decision | 16 of 60 | 24 of 60 | 32 of 60 |
| Explanations with a false statement, marked by hand | 7 of 15 | 9 of 15 | 12 of 15 |

- **Testing a reason.** I take the stated reason away and ask again 10 times. If the setting
  barely moves, that was not the real reason. For the four agents, 12 more reasons could not
  be told apart, because two agents had asked for nearly the same setting.
- **"Balancing A and B"** passes only if taking A away and taking B away move the setting in
  opposite directions.
- **Electricity** rows leave out the times the AI said it did not know (0.4%, 9.2% and 3.9%).
  Most wrong figures came from the estimate I gave it, not from the AI.
- **The formula** left the worse-off person 1.12 °C outside their range in January, better than
  every AI version. In April it was 1.47 °C, about the same as the four agents (1.49), and it
  used more electricity there (390 against 320 kWh).
- **A second case** where 22 °C suited both people ran in January, without the talking
  version. Both AI versions then kept A and B within 0.15 °C of their range on average.

**My prediction was partly wrong.** I expected temperature predictions to fail more often than
facts or reasons, and more often 4 hours ahead than 1 hour. The facts and the 4 hour part held.
But reasons did worse than I thought: for every version, a smaller share of them held up than of the 4 hour
predictions.

**What happened in the talks.** B's agent came down from 23.9 to 23.0 °C on average, while A's
agent went up from 19.9 to 20.4. The coordinator then chose the setting A's agent ended on, and
not B's, in 67% of decisions, and B's and not A's in 5%. All three agents ended on the same
setting in 9 of 840.

**When only B was home** (120 of each AI version's 840 decisions), the average setting was:

| Halfway formula | One AI | Four agents | Four agents that talk |
| --- | --- | --- | --- |
| 24.0 °C | 21.8 °C | 21.4 °C | 21.0 °C |

Planning for A's return may explain part of this. The floor cools slowly, and in January the formula
left the room at about 24 °C when A came home at 20:00. But with talking the setting was lowest at
08:00 (20.5 °C), 12 hours before that. A likely cause is my own design: A's agent always makes a
request, and it asked for 19.8 °C on average while A was out. The energy agent also wants a low
setting, so B's agent is often alone against two. I have not tested this.

## What this does not show

- It is one simulated house, two made-up people, one language model and few runs. It says
  nothing certain about other buildings or models.
- **The "B can tolerate it" count and the look at when only B was home were not planned.** They came
  up after the results were known.
- When A's agent or the energy agent had said first that B could tolerate it, 34% of explanations
  for a setting below 23 °C said it too, against 6% otherwise. That is a link and does not prove
  that the messages caused it.
- The AI was told to choose a "fair" setting, which may push it to say "balancing".
- **The AI was not told about sunshine**, which warms this house. I noticed after the first runs
  and kept it that way so that the versions stay comparable. Without any sun, predictions 4
  hours ahead were still right only 56 to 61% of the time.
- 15 explanations per version is too few to say that talking makes them less truthful.
- The talks were limited to two messages per agent. I planned them after seeing the results of
  the other versions.
- An earlier version without AI had already shown me how the house behaves in both test periods.

## Next steps

- Give the agents a simple model of how the house heats up, and see whether their explanations
  become true. They cannot explain a building well if they do not know what warms it.
- Let an agent's say depend on whether its person is home, and see whether B is still left cold.
- Check claims about a person with that person's agent before they reach the explanation.
- Compare with model predictive control and with learned agents, and test with real people.

## Run it yourself

All decisions, messages and marks are in this folder, so the results can be recomputed for free:

```bash
pip install -r requirements.txt
python analyze.py          # every number in the table
python tolerate_claims.py  # the "B can tolerate it" counts
python only_b_home.py      # when only B was home
python make_charts.py
```

New runs need BOPTEST v0.8.0 on your computer and a DeepInfra key in `.env`. The whole study
cost $2.14.

| Where | What |
| --- | --- |
| [PLAN.md](PLAN.md) | The plan, written before the first run on the two test periods, and every later change with its date and reason |
| `person_agent.py`, `energy_agent.py`, `coordinator.py`, `discussion.py`, `single_model.py` | The agents and their full instructions |
| `checker.py`, `reason_check.py` | How claims and reasons are checked |
| `runs/` | Every decision, with what the AI was told, what it answered and what the house did |
| `marks_final.json` | The 45 explanations marked by hand |
| `reply_round.py`, `free_text_agents.py` | Earlier versions that were tried and replaced |

## Use of AI

An AI assistant helped me write the code and the texts, and it made the first pass of marking
the 45 explanations. I chose the question and the design with its help, and I read and approved
every mark.
