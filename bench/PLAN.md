# Plan for the hard set, written before any hard run (2026-12-25T09:55Z)

- Batches: H20, H50, H100, H200 (20 to 200 invoices), two of each size if usage allows. Every setup gets the same batches.
- Setups, model (sonnet, medium effort) and prompts stay the same as in the first run, except the rules text (rules_hard.md) and the fixed equal-budget rule.
- Team size: one worker per 10 invoices. At most 4 calls at once for every setup.
- A run that ends without a usable answer counts as a failure with F1 0. Only runs stopped by the plan's usage limit are repeated, and this is reported.
- The team wins at a size if it beats both K and O2 by at least 5 F1 points, the gap is too large to be chance, and it costs at most 3 times K.
- With one or two batches per size, chance cannot be ruled out. Results are called a trial, not a verdict.
- No prompt is changed after seeing results. Stop at about $40 of list-price usage in total.

## Changes made after the first hard results (2026-12-25T09:58Z)

- K's reading prompt said only "vat": 0 and the model sometimes copied the VAT amount instead of the rate. That is unclear wording by the test author, so the prompt now says "VAT rate in percent". K is rerun; the first runs are kept and published as "K, first prompt". No other prompt changed.
- Two more jobs, at the owner's request, fixed before any run of them: S (replay a stock ledger, 50 and 200 messages) and P (find duplicate customers, 100 and 400 records). Same setups, model and scoring (F1 on exact answers). One worker per 40 messages or 80 records. In these the leader may add a note for each worker.

## Second change and next batches (2026-12-25T10:09Z)

- K scored 0 on both stock logs because its reading prompt never gave it the product list, so it wrote "desk lamp set" for "desk lamp" and the replay broke. The prompt now lists the products. K is rerun; the zeros are kept as "K, first prompt".
- H20, H50, S and P up to 200/400 were solved by every agent setup, so further usage goes to volume: H200A, a second 100-invoice batch (H100B), a 600-message log (S600A), and two more single-agent runs on H100A to see whether its misses repeat. H20B, H50B, S50B, S200B, P100B, P400B and H200B are not run.

## Claims job, written before any run of it (2026-12-25T10:45Z)

Question: is there a point where agents that are each responsible for a part of the work beat one agent? Each claim is a separate investigation with file lookups. Sizes: 6, 20, 60 claims.
- O1 one agent; T leader + one worker per 5 claims + checker + leader; K a script gives each claim to its own agent, no leader; O2 one agent repeated within the team's money, passes side by side, most common answer per claim (skipped if the money buys only one pass).
- At most 8 agents at once in every setup. Every setup has the same tools: Read, Grep, Glob.
- Right means cause and refund both exact.
- The team beats one agent at a size if (a) it gets at least 5 points more claims right, or (b) it is at most 1 claim behind and either at least twice as fast or at least 25% cheaper. All parts of the result are reported, including what the team loses on.
- If K does as well as T, that is reported too: it means splitting helps but the leader and checker do not.
- Cap: about $40 at list prices for this job. Repeats go to the sizes where the answer is close.

## Result so far and the diary job, written before any run of it (2026-12-25T10:53Z)

- Claims, 6/20/60: the team did not meet the win rule at any size. One agent read whole folders in a few lookups, so the work was separate but not bulky.
- New job M: long project diaries (about 130,000 characters each) that must be read in full. 3, 9 and 27 projects. At 27 the text is close to the model's 1,000,000-token memory. Four answers per project (owner, date, budget, number of moves).
- Setups, tools, parallel limit and the win rule are the same as for claims: (a) at least 5 points more answers right, or (b) at most one answer behind and at least twice as fast or at least 25% cheaper. One worker per 3 projects.
- This is the last job. Whatever it shows is what the page says. The total for claims and diaries stays under $40.

## After the diary runs (2026-12-25T10:59Z)

- M27A is not counted as evidence on "too much to hold": the single agent noticed the repeating filler sentences of the generator and searched around them (5 lookups), so it never had to read everything. Shown, but flagged.
- M3A, setup K was stopped by the test's own spending cap. Not a model failure; shown as stopped.
- The 13 repeat passes (O2) on M27A were stopped by hand because the cap was applied per pass, not to all together. They left no record and their cost is unknown.
- By the written rule the team "wins" at 20 claims, 20 right against 19. That is one claim in one run and it was gone at 60.
- By the same rule K (one agent per part, no leader or checker) wins at 9 diaries: 12 s against 29 s, same cost, one answer of 36 worse. One run.
