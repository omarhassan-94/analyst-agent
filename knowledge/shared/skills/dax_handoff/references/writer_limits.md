---
description: Measured accuracy of the fine-tuned writer by situation. Use it to decide how much to ask of one query.
---
# What was measured

| Situation | Result |
|---|---|
| Benchmark questions on AdventureWorks, original names, no examples | 93% correct |
| Same questions with every table and column renamed | 83% |
| Unseen data model (Contoso), template-style questions | 83% |
| Five free-form business questions through the whole agent | 3 of 5 correct |
| New question shapes it was never trained on (46 questions) | 4 correct (9%), even with engine-error retries |

## How to read this
- Inside its trained shapes the writer is a reliable query author. Give it one familiar shape per step.
- Outside them it fails often and fluently: the query may run and return a plausible but wrong table. Verify every result against a control total.
- Engine-error retries help only a little. Changing the request (simpler grain, one measure per query) helps more.
- Contoso showed the writer transfers to a different model when the question is a familiar kind. It still invents functions on harder shapes (rolling windows, concentration, count above a threshold): break those into a monthly or per-member table and finish in Python.
