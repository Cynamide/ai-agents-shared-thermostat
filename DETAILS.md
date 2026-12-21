# All the numbers, and how I checked them

The [README](README.md) tells the story. This page has the full results behind it.

## The setup

- **The house** is `bestest_hydronic_heat_pump` from BOPTEST v0.8.0, a house in Brussels with one
  shared space of 192 m². It is heated through the floor, so it reacts slowly, and it cannot cool.
- **The test weeks** are BOPTEST's two standard periods for this house, 14 days each. The house runs
  for 7 days before each one, so that every version starts from the same state.
- **The built-in thermostat** holds 21.2 °C when its own schedule expects people and 20.5 °C when it
  does not.
- **The halfway formula** looks at who is home at any point in the next 4 hours. It picks the middle
  of their preferences, or 15 °C if nobody is home.
- **The electricity estimate** is a formula that I fitted to this house on days outside the test
  weeks. The energy agent gets the result for every setting from 15 to 25 °C.
- **The language model** is `gpt-oss-120b` with low reasoning effort and temperature 1. Every question
  gets its own random seed.
- **What the coordinator and the One AI version see** besides the requests or wishes: the time, the
  room temperature now and 4 hours ago, the last setting, and the outdoor temperature 4 hours ago,
  now and in 4 hours.
- **Unusable answers.** If an answer is incomplete or not a number from 15 to 25, I ask once more. If
  that fails too, the old setting stays. This never happened in the 2,520 decisions of the main
  comparison. It happened once in the 840 decisions of the "fair" test.

## Were the explanations true?

The first table checks the form that the AI fills in beside each explanation, for all 840 decisions
per version. The simple guesses show how often you would be right without any AI.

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

I also tested 60 stated reasons per version, picked at random:

| | One AI | Four agents | Four agents that talk |
| --- | --- | --- | --- |
| The reason was real | 16 | 24 | 32 |
| The reason was not real | 44 | 24 | 27 |
| I could not tell | 0 | 12 | 1 |

And I checked every statement in 15 explanations per version. These are the first 15 of the same 60:

| | One AI | Four agents | Four agents that talk |
| --- | --- | --- | --- |
| Said something false | 7 | 9 | 12 |
| Said nothing false, but made the discomfort sound smaller than it was | 5 | 3 | 3 |
| Neither problem | 3 | 3 | 0 |

- **How I test a reason.** I ask the same question 10 times as it was, and 10 times without the
  stated reason. The reason is real if the average setting moves by at least 1 °C, and by more than
  two unchanged answers usually differ. "Balancing A and B" is real only if the setting moves one way without
  A and the other way without B. For the four agents, I could not tell for 12 reasons, because two
  agents had asked for nearly the same setting. With talking, this happened once.
- **"Balancing A and B"** was the stated reason in 152 of these 180 tests. It was real in 60, not
  real in 80, and I could not tell in 12.
- **Electricity.** The electricity rows leave out the times the AI said it did not know (0.4%, 9.2% and
  3.9%). Most of the wrong figures came from the estimate I gave it.
- **How I marked the texts.** Every statement is true, false, understated or impossible to check. "A
  bit cooler" is true up to 1 °C outside the range. Beyond that it is understated, which I do not
  count as false. "Stays near" means within 0.5 °C after 4 hours. I chose these rules after I had
  read the first 30 texts. Some false statements are close calls. For example, the room ended at
  21.1 °C when the text said it stays within 21 °C.
- **Closely read explanations.** 15 explanations per version are too few to say that talking makes them
  less truthful.
- **Sunshine.** The AI was not told about it. I noticed this after the first runs and kept it that
  way, so that the versions stay comparable. Without any sun, predictions 4 hours ahead were right
  56 to 61% of the time.

**My prediction was partly wrong.** I expected temperature predictions to fail more often than
facts or reasons, and more often 4 hours ahead than 1 hour ahead. I was right about the facts and
the 4 hours. I was wrong about the reasons. A smaller share of them was real than the share of 4
hour predictions that was right.

## Comfort and electricity

These are averages over all runs. The columns for A and B show the average distance in °C from their
range while they are home. The built-in thermostat and the formula always do the same, so they ran
once per month.

| | January A | January B | January kWh | April A | April B | April kWh |
| --- | --- | --- | --- | --- | --- | --- |
| Built-in thermostat | 0.30 | 1.88 | 668 | 0.63 | 1.59 | 340 |
| Halfway formula | 1.12 | 0.84 | 627 | 1.47 | 0.74 | 390 |
| One AI | 0.33 | 1.95 | 603 | 0.73 | 1.55 | 330 |
| Four agents | 0.38 | 1.85 | 607 | 0.80 | 1.49 | 320 |
| Four agents that talk | 0.14 | 2.43 | 612 | 0.60 | 1.84 | 322 |

- **Talking.** In January, every run with talking was worse for B than every run without it. The
  April runs overlap.
- **An easy case.** I also ran January with an A who likes 21 °C and a B who likes 23 °C, so 22 °C
  suits both. I did this twice per AI version, without the talking version. Both AI versions then
  kept A and B within 0.15 °C of their range on average.

## What happened in the talks

B's agent came down from 23.9 to 23.0 °C on average, and A's agent went up from 19.9 to 20.4 °C. The
coordinator then chose the final request of A's agent but not B's in 67% of decisions. It chose
B's but not A's in 5%. All three agents ended on the same setting in 9 of 840 decisions.

"Balancing A and B" was the stated main reason in 96% of the decisions with talking, 91% without
talking, and 73% for One AI.

When A's agent or the energy agent had said first that B could tolerate the cold, 34% of the
explanations for a setting below 23 °C said it too. Without such a message it was 6%. This is a
link, and it does not prove that the messages caused it.

The messages between the agents had the same problem. All agents had been told that B is comfortable
from 23 to 25 °C. Still, in at least 76 of 840 decisions, an agent wrote that a lower setting is in
B's range or is tolerable for B. An AI assistant found these messages with word searches and read
them, so some may be missing (`analysis/false_range_claims.py`).

The example in the README is Saturday 12:00 in
[run 1](runs/discussion/main_day108_four-agents-with-discussion_1.jsonl), line 52. I chose it
because it is clear. It is not a typical case.

## When only B was home

This is the average setting over 120 of each AI version's 840 decisions.

| Halfway formula | One AI | Four agents | Four agents that talk |
| --- | --- | --- | --- |
| 24.0 °C | 21.8 °C | 21.4 °C | 21.0 °C |

The agents may have planned for A's return. The floor cools slowly, and in January the formula left
the room at about 24 °C when A came home at 20:00. But the agents that talked chose their lowest
settings at 08:00 (20.5 °C), 12 hours before that.

My own design is a likely cause. A's agent always makes a request, and it asked for 19.8 °C on
average while A was out. The energy agent also wants a low setting, so B's agent is often alone
against two. I have not tested this.

## The "fair" test

| January, average of 5 runs | Four agents | "fair" defined | Four agents that talk | "fair" defined |
| --- | --- | --- | --- | --- |
| Whoever was worse off each hour, °C | 1.95 | 1.40 | 2.46 | 1.75 |
| A, °C | 0.38 | 0.68 | 0.14 | 0.53 |
| B, °C | 1.85 | 1.26 | 2.43 | 1.58 |
| Setting when only B is home, °C | 21.5 | 22.4 | 20.8 | 22.2 |
| Electricity, kWh | 607 | 628 | 612 | 612 |
| Explanations that say B can tolerate less than 23 °C | 4 of 420 | 0 of 420 | 52 of 420 | 22 of 420 |

In January, both people are home in 206 of the 258 hours in which anyone is home. No temperature can
bring the worse off person closer than 1 °C in those hours, so the best possible score on the first
row is 206 / 258 = 0.80 °C.

The formula scored 1.20 °C on the first row. Half of the gap to it meant 1.57 °C or less for the
four agents and 1.83 °C or less with talking. Every new run was better than every old one. With
"fair" defined, every run with talking was still worse for B than every run without it.

## Smaller limits

- I told the AI to choose a "fair" setting, which may push it to say "balancing".
- I planned a round of replies before I had any results. After a one day trial I replaced it with the
  open talks, because A's agent never learned that B had objected. I had seen the results of the
  other versions by then. [PLAN.md](PLAN.md) has the full story.
- An earlier version without AI had already shown me how the house behaves in both test periods.
- I have not compared the agents with model predictive control or with agents that learn.
