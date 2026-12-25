---
description: "How to turn a business question into a verified answer: definitions, plan, checks, answer format. Read before planning any non-trivial question."
---
# Analytical method

## 1. Pin down the question
Write the question as one sentence with a measure, a population, a time window and a grain: "total sales (measure) of reseller orders (population) in FY2019 (window) by product category (grain)". Whatever you cannot fill in is an assumption to put in the plan, or, if it changes the numbers a lot, the one question to ask.

Vague words and how to resolve them:
| User says | Resolve by |
|---|---|
| best / top / most profitable | Say which measure (sales, margin amount, margin %). Default: the amount, not the percentage. |
| loyal / valuable customers | Retention, order count or spend? Use the domain glossary's definition; ask if the domain gives none. |
| growth / trend | Needs two periods or a series. State both periods. Default: latest full period vs the same period a year earlier. |
| recent / last year / this month | The data ends on a fixed date (see domain.md). Anchor to that date, never to today. |
| run rate | Sales divided by the days in a stated window. Always state the window. |
| region | Country or sales region? Use the domain's hierarchy and say which level. |
| year | A bare number ("in 2019") is a calendar year; "FY" or "fiscal" is a fiscal year. Otherwise use the domain default and state it. |

## 2. Plan the smallest queries
- Ask each query for one clean grain (for example one row per product, or one row per customer and month) and finish the maths in Python.
- Prefer two simple queries and a Python step to one clever query. The writer is reliable on simple shapes only.
- Always include a control query when a filter matters: the unfiltered total of the same measure for the same scope.
- State the plan to the user through `submit_plan` before running anything.

## 3. Check every table before using it
- Row count plausible? Totals match the control totals? Min and max dates inside the window? No unexpected blanks or placeholder members?
- A filtered total equal to or larger than the unfiltered total means the filter was dropped. Say what is wrong and re-request.
- Compare shares and sums against the control query. A result that does not reconcile is not an answer.

## 4. Calculate in Python
Use `run_python` for shares, ratios, averages of rates, year-on-year change, ranks and any join between two result tables. Use only the standard library. Print what you need to see.

## 5. Answer
- Lead with the answer in one or two sentences with the key numbers.
- Add a small table when there are several items. Round sensibly (millions with one or two decimals, percentages with one).
- End with the definitions and assumptions you used, one per line, and the data window.
- Say what you could not do and why. Never present an unverified number as fact.
