# When does a team of AI agents beat one agent?

A small benchmark: five office jobs, four ways to organise the agents, 70 recorded runs with Claude Sonnet 5.6. Every prompt, answer, cost and time is in this repository.

**Short answer:** in these tests, almost never. One agent was right nearly every time, and a team with a leader and a checker cost more for next to nothing. Splitting the work paid off in speed when the parts were bulky and independent, and then without a leader.

[![The results page](docs/page.png)](https://unhand-studio.vercel.app/team-or-one/)

[Open the interactive page](https://unhand-studio.vercel.app/team-or-one/) to replay the runs call by call.

## Results

The largest fair batch of each job: right answers, cost at list prices, time.

| Job | Code in charge | One agent | One agent, repeated | Team |
|---|---|---|---|---|
| Match 200 invoices to orders | 110/110, $3.73, 352 s | 109/110, $0.75, 136 s | 109/110, $1.45, 473 s | 110/110, $1.75, 221 s |
| Replay a log of 600 stock messages | 81/82, $3.11, 313 s | 82/82, $0.25, 77 s | 82/82, $1.20, 255 s | 81/82, $1.30, 289 s |
| Find duplicates in 400 customer records | 160/160, $1.75, 268 s | 160/160, $0.19, 50 s | 160/160, $0.49, 208 s | 160/160, $0.50, 102 s |
| Settle 60 late-delivery claims | 60/60, $2.15, 65 s | 60/60, $0.39, 74 s | 60/60, $1.23, 81 s | 60/60, $1.48, 111 s |
| Read 9 project diaries, 1.2M characters | 35/36, $1.87, 12 s | 36/36, $1.83, 29 s | not run | 36/36, $2.91, 50 s |

`python verify.py` prints the table for all 17 batches.

- **Code in charge:** an ordinary program runs the job. For invoices, stock and customers, the model only copies fields out of each document and code compares them. For claims and diaries, code gives every part to its own agent.
- **One agent:** one call does everything.
- **One agent, repeated:** the same agent several times within the team's budget, then a vote. This separates "a team helps" from "more money helps".
- **Team:** a leader splits the work, workers do it, a checker reviews, the leader reports.

## What I took from it

1. **Start with one agent.** On 200 invoices the team found one more error out of 110, for 2.3 times the money.
2. **If the parts are independent and speed matters, split in code.** One agent per diary took 12 s instead of 29 s at about the same cost, with one answer of 36 wrong. The leader and checker made it slower than a single agent.
3. **Do not split steps that depend on each other.** On the 600-message log the leader gave each worker a few products, but building a kit from one product uses up others. The workers got 41 of 82 answers right. The checker replayed the whole log alone and repaired all but one.
4. **Check the harness before blaming a setup.** Two unclear prompts of mine made "code in charge" look bad, down to 0 of 59. Both were fixed and rerun, and the first scores are kept, marked `first_prompt`.

## Limits

- **It is a trial.** Most batches were run once per setup, so a gap of one or two answers can be chance. One agent missed 3 of 55 errors in one run and none in two repeats of the same batch.
- **The jobs were too easy for one agent.** These runs cannot show how much a team helps when a single agent struggles.
- **The 27-diary batch does not count.** The single agent noticed that the synthetic text repeats and searched around it instead of reading it all.
- **Times are approximate.** Several batches ran at once on one computer. The repeated agent also waited for its first pass on invoices, stock and customers, so it looks slower than it has to be.
- **One model, synthetic documents,** written by the same project that runs the test.
- One run was stopped by my spending cap (3 diaries, code in charge). Another 13 repeat passes on the 27 diaries were stopped by hand and left no record, so the $64.51 total leaves them out.

## Check it yourself

Python 3.13, no packages. Rebuild all documents and answer keys, then score the recorded runs again, without a model:

```
python verify.py
```

Run the setups with scripted answers, also without a model:

```
cd bench
python generate.py
python run.py --batches 5A --cap 5 --auth fake --out runs-fake
```

Scripted answers only test the plumbing, so the scores mean nothing.

Run it for real with [Claude Code](https://claude.com/claude-code) installed and signed in. `--cap` limits the spending in dollars:

```
python run.py --batches 5A --cap 1 --auth subscription --out runs-new
python claims.py
python run_parts.py --batch C6A --cap 2 --auth subscription --out runs-new
```

## What is where

| Path | Contents |
|---|---|
| `bench/generate*.py`, `tasks.py`, `claims.py`, `diaries.py` | build the documents and answer keys from fixed seeds |
| `bench/run.py`, `run_parts.py` | the four setups |
| `bench/match.py`, `jobs.py` | comparison in plain code, scoring, prompts per job |
| `bench/rules*.md` | the rules every setup gets |
| `bench/PLAN.md` | working notes: what counts as a win, what changed on the way |
| `runs/` | 70 runs, one file each |

Documents and rules are not repeated inside the recorded prompts: `{{doc D001}}` and `{{rules rules.md}}` mark where they stood. Local folder paths were removed.

## Related

- [claude-gui](https://github.com/hnvor/claude-gui), my control room for teams of Claude Code agents. This test asks when such a team is worth it.
- Kim et al., [Towards a Science of Scaling Agent Systems](https://arxiv.org/abs/2512.08296).
- Anthropic, [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system).

Built with Claude Code. Not affiliated with Anthropic.
