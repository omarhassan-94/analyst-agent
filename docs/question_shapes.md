# Question shapes per family

Companion to `docs/question_catalog.md`. A **shape** is one kind of question with one logic: wordings, filters, dimensions and measures vary inside a shape, the logic does not. **H** marks the shape held out of training (used only for testing). Everything else is trained.
Families 1, 2, 4, 5 and 8 (totals, ranking, period comparison, trends, thresholds) are already trained and are not repeated here.

Checked on the model: ship and due dates join the Date table through inactive relationships (`USERELATIONSHIP` works); date keys are integers like 20170707; customers exist only for internet orders, resellers only for reseller orders.

## Part A: families the model has never seen

### 6. Run rate and pacing
| Shape | Example question | New construct |
|---|---|---|
| 6a daily run rate for a window, ranked | Top 10 products by daily sales over the last 30 days of data | total over window divided by days in window |
| 6b projected full year | If this fiscal year keeps its pace, what will sales reach? | year-to-date divided by days elapsed, times days in year |
| 6c below own run rate | Which products sell less per day this month than their previous 3 months? | two windows per group, compare |
| 6d run rate by dimension, two windows | Daily sales per country now versus the window before | two window rates side by side |
| **6c is H** | | |

### 11. Active-customer retention
| Shape | Example question | New construct |
|---|---|---|
| 11a month to month, counts | Per month, customers who ordered and how many ordered the next month | customer sets of two months, `INTERSECT` |
| 11b by a dimension | The same by customer country | same, per group |
| 11c year to year | Of customers who bought in FY2019, how many bought again in FY2020? | sets over two periods |
| 11d quarter to quarter | Quarterly retention of customers | sets over consecutive quarters |
| **11d is H** | | |

### 12. Lapsed and win-back
| Shape | Example question | New construct |
|---|---|---|
| 12a bought before, not after | Customers who bought in 2019 but not in 2020, with their 2019 spend, top 20 | `EXCEPT` of two sets |
| 12b no recent order | Customers with no order in the 90 days before 2020-06-15 | max order date per customer versus a fixed date |
| 12c share lost | What share of 2019 customers did not return in 2020, by country? | set difference, ratio |
| 12d reactivated | Customers who came back after a gap of 180 days or more | gap between consecutive orders |
| **12d is H** | | |

### 13. Set logic
| Shape | Example question | New construct |
|---|---|---|
| 13a bought in both periods | Customers who bought in both 2018 and 2019 | `INTERSECT` |
| 13b two categories | Customers who bought both Bikes and Accessories | per-customer intersect on a product attribute |
| 13c only one category | Customers who only ever bought Bikes | `EXCEPT` of two sets |
| 13d every quarter | Customers who ordered in every quarter of FY2019 | per-customer count of distinct periods equals the number of periods |
| **13d is H** | | |

### 14. Co-purchase
| Shape | Example question | New construct |
|---|---|---|
| 14a top pairs | Which two subcategories appear together most often in the same order? | self-join of order lines |
| 14b what goes with X | What else is bought in orders that contain Road Bikes? | orders of a filter, then other items |
| 14c share of orders with both | What share of orders contain both Helmets and Bikes? | two order sets, intersect, ratio |
| 14d lift of a pair | Lift of Helmets with Mountain Bikes | support of pair divided by product of supports |
| **14d is H** | | |

### 15. Customer value (RFM)
| Shape | Example question | New construct |
|---|---|---|
| 15a recency | Customers ranked by days since last order as of 2020-06-15, top 20 | date difference from a fixed date |
| 15b frequency buckets | Customers by number of orders: 1, 2, 3, 4 or more | bucketing then count |
| 15c VIP rule | Customers in the top 10% of spend with 3 or more orders | percentile threshold with a second condition |
| 15d RFM score | Segment customers by quintile scores for recency, frequency and spend | three rankings combined |
| **15d is H** | | |

### 16. Time gaps (order, due, ship)
| Shape | Example question | New construct |
|---|---|---|
| 16a days to ship | Average days from order to ship by territory | date difference between two key columns |
| 16b shipped late | Share of orders shipped after their due date, by channel | `USERELATIONSHIP` or key comparison |
| 16c between orders | Average days between a customer's consecutive orders | consecutive-order gap per customer |
| 16d longest gap | Customers with the longest gap between two orders | max of gaps |
| **16c is H** | | |

### 17. Distribution
| Shape | Example question | New construct |
|---|---|---|
| 17a by order count | How many customers placed 1, 2, 3 or more orders? | per-customer count, then group by it |
| 17b order size bands | How many orders fall in under 500, 500 to 2,000, over 2,000? | band the order total |
| 17c price bands | Units and sales by list price band | band a column |
| 17d by weekday | Sales and orders by day of week | derived date attribute |
| **17b is H** | | |

### 18. Price, volume and mix (kept; one pinned definition)
Compare two periods (0 = earlier, 1 = later) at product (SKU) level. Price per unit P = sales / units, units Q, for products sold in both periods. R = sales.
- **Price effect** = sum over products of (P1 - P0) x Q1
- **Volume effect** = (total Q1 / total Q0 - 1) x total R0 (the change in total units, at the earlier average price)
- **Mix effect** = sum over products of P0 x (Q1 - Q0 x total Q1 / total Q0) (the shift between products)
- Products sold in only one period are reported on a separate line ("new / discontinued") so the three effects plus that line add up exactly to the total change in sales. This sum is also the verification check for every generated answer.

| Shape | Example question | New construct |
|---|---|---|
| 18a price effect | How much of the sales change between FY2018 and FY2019 came from price? | per-product price in both periods, weighted by later units |
| 18b volume effect | ...from selling more or fewer units overall? | totals of units and earlier sales |
| 18c mix effect | ...from a shift between products? | per-product units against the scaled earlier units |
| 18d all three with the total | Break the change in sales between FY2018 and FY2019 into price, volume, mix and new/discontinued | the four lines in one table |
| **18c is H** | | |

## Part B: families partly trained (add shapes, not whole new families)

| Family | New shapes to add | H |
|---|---|---|
| 3 Concentration | share of top 10% of customers; products needed to reach 80% of sales; ABC class counts by sales; ABC class of a named product | ABC class counts |
| 7 Variance vs own average | months above average plus one standard deviation; products below their own trailing 12-month average | the standard-deviation one |
| 9 Ratios | units per order; revenue per customer; average discount weighted by sales; items per order by channel | items per order |
| 10 Repeat | repeat within 60 days; repeat rate by first-order category; second-order rate by country | repeat within 60 days |
| 19 Discount and margin | margin by discount band; share of sales discounted; margin erosion by category year over year | erosion year over year |

## Volume
About 65 shapes. Around 40 to 60 training examples per shape (wordings, filters, dimensions, measures, plus the renamed-schema copies already used), so roughly 3,000 to 4,000 new examples on top of the current 1,500. About 15 held-out shapes, 5 to 10 test questions each, give a 100 to 150 question held-out test. Each example has an independent Python answer and is verified in Fabric.

## Not planned, because the model has no data
Inventory turnover, budget versus actual, funnels and conversion, returns, promotion effectiveness.

## Open decisions for you
1. Cut any shape that no business user would ask, and add any that are missing.
2. Check the H choices. Each H must look like a variation of its trained siblings, or the test is unfair; or truly new, in which case it measures your "never seen" worry directly.
3. Family 18 is kept, with the pinned definition above; check that you are happy with it.

## Build status
| Batch | Families | Trained shapes (verified in Fabric) | Held-out shapes (test only) | Status |
|---|---|---|---|---|
| 1 | 11, 12, 13 | retention_monthly, retention_by_country, retention_between, lapsed_count, lapsed_top, lapsed_recent, lapsed_by_country, both_count, both_top, both_categories, only_category (495 train + 22 val) | retention_quarterly, reactivated, every_quarter (9 test) | done: 526 of 526 verified |
| 2 | 16, 17 (time gaps, distribution) and 6 (run rate) | ship_days, unshipped_orders, orders_per_customer, price_bands, by_weekday, run_rate_top, projected_year, run_rate_compare (300 train + 16 val) | order_gaps, longest_gaps, order_size_bands, below_prior_rate (14 test) | done: 330 of 330 verified |
| 3 | 14, 15 (co-purchase, customer value) | co_purchase_pairs, companions, both_share, recency_top, recency_bands, vip_customers (219 train + 18 val) | lift, rfm_segments (8 test) | done: 245 of 245 verified |
| 4a | 18 price, volume, mix | pvm_price, pvm_volume, pvm_all (135 train + 9 val) | pvm_mix (3 test) | done: 147 of 147 verified; the four lines sum to the total change |
| 4b | partly trained families 3, 7, 9, 10, 19 | top_share, products_to_share, units_per_order, revenue_per_customer, second_order_by_country, repeat_by_first_year (135 train + 10 val) | abc_counts, months_above_std, items_per_order, repeat_within_days, margin_change (15 test) | done: 160 of 160 verified |
Code: `adapter/datagen/builders2.py` (shapes), `adapter/datagen/generate2.py` (sampling), output `data/dax_pairs/new_{train,val,test}.jsonl`, checks `eval/results/new_*_verify.jsonl`.
Lessons from batch 1: a blank is not 0 (add `+ 0` to counts and ratios); counting something per customer through the Date table counts the whole calendar, so count through Sales.

Batch 2 notes: code `adapter/datagen/builders3.py`, `adapter/datagen/generate3.py`, output `data/dax_pairs/new2_{train,val,test}.jsonl`. Shipping in AdventureWorks is constant (every shipped order ships 7 days after the order, due 10 days after, nothing ships late), so ship-time shapes teach the date arithmetic, not varying answers; orders placed after about 2020-06-08 have no ship date yet. Fix found: per-order totals need an explicit CALCULATE, and dimension members without sales (Corporate HQ, FY2021, blank dates) must be filtered out of grouped queries.

Batch 3 and 4 notes: code `adapter/datagen/builders4.py` to `builders6.py`, `generate4.py` to `generate6.py`, outputs `data/dax_pairs/new3_*`, `new4_*`, `new5_*`. Family 19 discount shapes were dropped: `Unit Price Discount Pct` is 0 on every row, so only margin change was built (held out). Other fixes: a column cannot be used inside the same ADDCOLUMNS that defines it (nest two); a blank compares as less than or equal to a number in FILTER, so add NOT ISBLANK; SUMMARIZECOLUMNS cannot take a bare `CustomerKey <> -1` filter next to a distinct count (wrap in CALCULATETABLE). Small shapes have few distinct parameter combinations (products_to_share 16, vip_customers 9, top_share 37), and some validation records repeat training DAX, so drop val rows whose DAX is in train when assembling.
Totals of new verified data: 1,284 train (495 + 300 + 219 + 135 + 135), 75 val, 49 held-out test records.
