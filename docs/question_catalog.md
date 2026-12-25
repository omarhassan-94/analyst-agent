# Business question catalog (research draft)

Goal: list the kinds of questions business users ask of sales data, independent of any tool or model, then map them to AdventureWorks and decide which become training templates. Built from public material (see Sources); no public source has a ready list of DAX questions, so the families below are our synthesis.

"In training" = the current 1,500-example set (363 original-schema examples per kind). Y = yes, P = partly, N = no.

## AdventureWorks limits
Available: sales amount, quantity, cost, discount %, order / due / ship dates, orders, customers (internet only), resellers (reseller only), territory, product hierarchy, fiscal calendar.
Not available: inventory, budget or plan, returns, promotions, web funnel, customer-level sign-up date. So: no inventory turnover, no budget-vs-actual, no funnels. Due and ship dates make order-to-ship and on-time questions possible.

## Families

| # | Family | Typical questions | Roles | In training | DAX construct it needs |
|---|---|---|---|---|---|
| 1 | Totals and breakdowns | Sales by region; units by colour; average order value | all | Y | SUMMARIZECOLUMNS, measures |
| 2 | Ranking | Top / bottom N products, customers; best subcategory per category | all | Y | TOPN, GENERATE |
| 3 | Share and concentration | Share of total; share from top 10% of customers; 80/20 (Pareto, ABC classes) | finance, sales | P (cumulative share only) | running totals over a ranked table |
| 4 | Period comparison | vs last month / quarter / year; YTD vs prior YTD | finance, sales | Y | DATEADD, DATESYTD, REMOVEFILTERS |
| 5 | Trend and growth | Monthly series, rolling 3 / 6 months, growth rate, seasonality | finance, sales | Y | window functions, series |
| 6 | Run rate and pacing | Daily run rate, projected full year, products trending below their own run rate | finance, ops | N | windowed totals divided by days |
| 7 | Variance against own average | Months above or below normal, products under their usual level | ops, finance | P | per-group average, then compare |
| 8 | Thresholds | How many products sell over X; customers over Y orders | all | Y | filtered counts |
| 9 | Ratios of counts | Orders per customer, units per order, revenue per customer | product, sales | P | two distinct counts, divide |
| 10 | Repeat and cohort retention | Repeat rate, N-month retention of a cohort, revenue from a cohort | product, marketing | Y (cohorts), P (repeat) | first-order month per customer |
| 11 | **Active-customer retention** | Month-to-month retention, retention by country | product, marketing | **N** | customer sets in consecutive months, INTERSECT |
| 12 | **Lapsed and win-back** | Customers who bought last year but not this year; no order in 90+ days; reactivated | marketing | **N** | set difference, EXCEPT |
| 13 | **Set logic** | Bought in both years; bought A but not B; bought in every quarter | marketing, product | **N** | INTERSECT / EXCEPT / per-customer counts |
| 14 | **Co-purchase (basket)** | Products bought together; support, confidence, lift of a pair | product | **N** | self-join on orders, pair counts |
| 15 | **RFM segments** | Recency, frequency, value scores; VIP, at-risk, lost customers | marketing | **N** | per-customer metrics, bucketing |
| 16 | **Time gaps** | Days between first and second order; order to ship days; share shipped late (ship after due) | ops | P (cohort gaps) | date differences per order |
| 17 | **Distribution** | Customers by number of orders; sales by price band; orders per day | product, ops | **N** | bucketing then counting |
| 18 | Price, volume and mix | Why did sales change: price, volume or mix; margin change by category | finance | N | two-period decomposition |
| 19 | Discount and margin | Margin by discount band; discount rate by product; margin erosion | finance, sales | P | band grouping with weighted ratios |

Bold families are where the free-form tests broke or where training has no examples. They are the held-out candidates and the main training additions.

## Definitions the analyst must settle (taught in the skill file)
- Retention rate, repeat purchase rate and churn are different calculations on different denominators; state which one (Brevo).
- "Lapsed" has no fixed threshold: 90 to 180 days or 6 to 12 months are both used, ideally set from the customer's own buying cycle (Personizely, Wisepops, CleverTap).
- Run rate, velocity, growth and mix each need a stated window and unit.
- Segment definitions (RFM, ABC classes) are subjective; propose a default and ask.
- A blended average can hide cohorts that collapsed; offer a cohort view when a trend looks flat.

## From question to templates (proposal)
1. Per family, 3 to 6 shapes (for example family 12: "bought last year not this", "no order in N days", "reactivated after N days").
2. Cross each shape with the dimensions and filters of the model (country, category, channel, fiscal year, calendar range, top N), plus the filter styles we found missing ("Exclude member", calendar-year ranges).
3. Several wordings per shape; analyst handoffs written in the trained format.
4. Reference DAX plus an independent Python answer for each, verified in Fabric, as before.
5. Hold out whole shapes (not only wordings) for an honest generalization test; train on everything else; retrain from the base model on the combined set.
6. Repeat on Contoso for a second data model (no customer key there, so families 10 to 13 and 15 stay AdventureWorks-only).

## Sources
- [Microsoft: chat with your data in Power BI Copilot](https://powerbi.microsoft.com/blog/the-next-era-of-copilot-in-power-bi-chat-with-your-data) and [Copilot report-page prompts](https://learn.microsoft.com/power-bi/create-reports/copilot-prompts-report-pages)
- [ThoughtSpot Spotter best practices](https://docs.thoughtspot.com/cloud/10.8.0.cl/spotter-best); [Tableau Ask Data](https://help.tableau.com/current/online/en-gb/ask_data.htm) (retired in 2024)
- [CORGI business text-to-SQL benchmark](https://arxiv.org/abs/2510.07309v4); [BEAVER enterprise benchmark](https://arxiv.org/abs/2409.02038); [BI-Bench](https://arxiv.org/pdf/2609.20886); [DAXBench v2](https://www.sqlbi.com/blog/marco/2026/10/27/dax-llm-benchmark-v2/?aff=nl)
- Open projects: [Databao Agent](https://pypi.org/project/databao-agent), [Project Text2SQL](https://github.com/Joe-ElM/Project-Text2SQL), [Vercel OSS Data Analyst](https://vercel.com/oss-data-analyst)
- E-commerce retention and repeat purchase: [Brevo](https://www.brevo.com/blog/ecommerce-customer-retention-strategies/), [Klaviyo](https://www.klaviyo.com/au/solutions/analytics/ecommerce-analytics), [Shopify](https://www.shopify.com/enterprise/blog/ecommerce-customer-retention)
- Product analytics: [Mixpanel](https://mixpanel.com/blog/what-is-product-management-analytics), [Amplitude](https://amplitude.com/explore/analytics/product-analytics-guide), [Pendo](https://www.pendo.io/10-questions-you-can-answer-with-pendo-data/)
- Operations KPIs: [ShipBob](https://www.shipbob.com/uk/blog/supply-chain-metrics/), [Sage](https://www.sage.com/en-us/blog/supply-chain-kpis/), [Shopify](https://www.shopify.com/blog/supply-chain-kpi)
- Basket and RFM: [Oracle market basket analysis](https://docs.oracle.com/en/industries/retail/ai-foundation-cloud-service/25.2.301.0/aifug/market-basket-analysis.htm), [RFM (TechTarget)](https://www.techtarget.com/news/RFM-analysis-recency-frequency-monetary/843029/), [RFM (Shopify)](https://www.shopify.com/blog/rfm-analysis)
- Pareto and ABC: [Shopify ABC analysis](https://www.shopify.com/blog/abc-analysis), [BDC Pareto analysis](https://www.bdc.ca/en/articles-tools/operations/operational-efficiency/pareto-analysis-simple-tool-prioritize-efficiency-improvements)
- Discounts and price-volume-mix: [McKinsey](https://www.mckinsey.com/capabilities/growth-marketing-and-sales/our-insights/pricing-and-promotions-the-analytics-opportunity), [FTI price-volume-mix](https://www.fticonsulting.com/en/spain/insights/white-papers/quantifiable-approach-price-volume-mix-analysis)
- Churn and win-back: [Personizely](https://www.personizely.net/glossary/customer-winback), [Wisepops](https://wisepops.com/glossary/customer-reactivation), [CleverTap](https://clevertap.com/blog/customer-winback-strategies/)
- AdventureWorks community analyses: [Medium walkthrough](https://medium.com/@Splendor001/analyzing-sales-and-customer-data-in-adventureworks2019-using-sql-999c47bc8d80), [Maven Analytics project](https://mavenanalytics.io/project/3484)
