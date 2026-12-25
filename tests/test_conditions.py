"""Typed filter conditions are checked against the schema before the DAX writer sees them."""
from types import SimpleNamespace as C

import pytest

from analyst_agent.app import knowledge


def cond(column, op, *values):
    return C(column=column, op=op, values=list(values))


def check(domain, *conditions):
    return knowledge.check_conditions(domain, list(conditions))


def test_valid_conditions_are_rewritten_in_the_writers_phrasing():
    problems, rendered = check("contoso", cond("Calendar[Year]", "=", "2012"), cond("Calendar[DateKey]", "between", "2012-01-01", "2012-03-31"))
    assert problems == []
    assert rendered == ["Calendar[Year] = 2012", "Calendar[DateKey] from 2012-01-01 to 2012-03-31"]


def test_unknown_column_is_rejected():
    problems, _ = check("contoso", cond("Calendar[Date]", "=", "x"))
    assert any("does not exist" in p for p in problems)


def test_integer_column_rejects_text():
    problems, _ = check("contoso", cond("Calendar[Year]", "=", "twenty"))
    assert any("not a number" in p for p in problems)


def test_text_column_only_accepts_listed_values():
    problems, _ = check("contoso", cond("Channel[ChannelName]", "=", "Mail"))
    assert problems and "not one of them" in problems[0]
    assert check("contoso", cond("Channel[ChannelName]", "=", "Online"))[0] == []


def test_fiscal_year_value_must_match_whole_token():
    assert check("adventureworks", cond("Date[Fiscal Year]", "=", "2019"))[0]       # "2019" is not "FY2019"
    assert check("adventureworks", cond("Date[Fiscal Year]", "=", "FY2019"))[0] == []


@pytest.mark.parametrize("domain,column,values", [
    ("contoso", "Calendar[Year]", ["2016"]),
    ("adventureworks", "Date[Date]", ["2020-07-01", "2021-06-30"]),
])
def test_period_without_sales_is_refused(domain, column, values):
    op = "between" if len(values) == 2 else "="
    problems, rendered = check(domain, cond(column, op, *values))
    assert rendered == [] and any("no sales" in p or "selects nothing" in p for p in problems)


def test_between_needs_two_values():
    problems, _ = check("contoso", cond("Calendar[Year]", "between", "2012"))
    assert problems


def test_handoff_names_flag_invented_tables_and_columns():
    problems = knowledge.check_handoff_names("adventureworks", ["Sales", "Nope"], ["Sales[Sales Amount]", "Date[Year]"])
    assert any("table 'Nope'" in p for p in problems)
    assert any("Date[Year]" in p for p in problems)
