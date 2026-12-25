"""Build the reference files of the DAX-writing skill (knowledge/writer_skill/references/) from verified training examples.

The skill gives a general model the same query templates the adapter was fine-tuned on, as worked examples instead of weights.
Only the training split is used, so benchmark and held-out questions never appear in it.
    python adapter/scripts/make_writer_skill.py
"""
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "knowledge" / "writer_skill" / "references"
FILES = ["train_final", "new_train", "new2_train", "new3_train", "new4_train", "new5_train"]
PER_KIND = 2

GROUPS = {
    "aggregates": ("Totals, lookups, group-bys, top N, shares and thresholds",
                   ["total", "lookup", "by_dim", "top_n", "top_per_group", "share", "above_threshold"]),
    "period_comparison": ("Comparing a period with an earlier one (week, month, quarter, year to date, same day last week or month)",
                          ["compare_week", "compare_week_by", "compare_month", "compare_month_by", "compare_month_yoy",
                           "compare_month_yoy_by", "compare_quarter", "compare_quarter_by", "compare_fytd", "compare_fytd_by",
                           "compare_day_vs_last_week", "compare_day_vs_last_month"]),
    "time_series": ("Monthly series with previous month or year, rolling averages, months against the average",
                    ["series_prev_month", "series_prev_year", "series_rolling3", "series_rolling6", "monthly_avg", "months_vs_average"]),
    "cohorts": ("Customer cohorts: retention grids, cohort revenue, return windows, time to second order",
                ["cohort_new", "cohort_retention", "cohort_revenue", "cohort_segment", "cohort_window", "cohort_return",
                 "cohort_interval", "repeat_customers", "repeat_by_first_year", "second_order_by_country"]),
    "retention_and_sets": ("Active-customer retention, lapsed customers, customers in both groups or only one",
                           ["retention_monthly", "retention_between", "retention_by_country", "lapsed_count", "lapsed_top",
                            "lapsed_recent", "lapsed_by_country", "both_count", "both_top", "both_share", "both_categories",
                            "only_category"]),
    "run_rate_and_timing": ("Daily run rate, projections, weekdays, shipping times, unshipped orders",
                            ["run_rate_top", "run_rate_compare", "projected_year", "by_weekday", "ship_days", "unshipped_orders"]),
    "distributions": ("Orders per customer, price bands, units per order, concentration and top-share questions",
                      ["orders_per_customer", "price_bands", "units_per_order", "order_stats", "revenue_per_customer",
                       "concentration", "top_share", "products_to_share"]),
    "co_purchase_and_value": ("Products bought together, recency, VIP customers",
                              ["co_purchase_pairs", "companions", "recency_bands", "recency_top", "vip_customers"]),
    "price_volume_mix": ("Splitting a revenue change into price, volume and mix effects", ["pvm_all", "pvm_price", "pvm_volume"]),
    "margin": ("Margin by product, category or period", ["margin_table"]),
}


def load():
    by = collections.defaultdict(list)
    for f in FILES:
        for line in (ROOT / "data" / "dax_pairs" / f"{f}.jsonl").read_text().splitlines():
            r = json.loads(line)
            if r.get("verified"):
                by[r["kind"]].append(r)
    return by


def main():
    by = load()
    OUT.mkdir(parents=True, exist_ok=True)
    used = set()
    for name, (title, kinds) in GROUPS.items():
        parts = [f"# {title}\n\nWorked examples from verified queries. The table, column and measure names belong to the AdventureWorks "
                 "model: copy the *structure*, and use only the names given in your request.\n"]
        for kind in kinds:
            rows = sorted(by.get(kind, []), key=lambda r: len(r["dax"]))
            used.add(kind)
            for r in rows[:PER_KIND]:
                req = json.dumps(r["request"], indent=1, ensure_ascii=False)
                parts.append(f"## {kind.replace('_', ' ')}\n\nRequest:\n```json\n{req}\n```\n\nQuery:\n```dax\n{r['dax']}\n```\n")
        (OUT / f"{name}.md").write_text("\n".join(parts))
        print(name, len("\n".join(parts)) // 1000, "KB")
    missing = set(by) - used
    if missing:
        print("kinds not in any group:", sorted(missing))


if __name__ == "__main__":
    main()
