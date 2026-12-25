"""The pre-run check refuses queries that use columns which do not exist, without calling the engine."""
from analyst_agent.app.dax_check import invented_refs

GOOD = """DEFINE
    MEASURE Sales[Total Sales] = SUM(Sales[Sales Amount])
EVALUATE
SUMMARIZECOLUMNS('Date'[Fiscal Year], 'Sales Territory'[Country], "Total Sales", [Total Sales])
ORDER BY [Total Sales] DESC"""


def test_valid_query_passes():
    assert invented_refs(GOOD, "adventureworks") == []


def test_invented_column_is_found():
    bad = GOOD.replace("'Date'[Fiscal Year]", "'Date'[Year]")
    assert invented_refs(bad, "adventureworks") == ["Date[Year]"]


def test_hierarchy_level_is_refused():
    bad = GOOD.replace("'Date'[Fiscal Year]", "'Date'[Date].[Year]")
    assert invented_refs(bad, "adventureworks") == ["Date[Date].[Year]"]


def test_order_by_and_string_literals_are_not_references():
    q = 'EVALUATE SUMMARIZECOLUMNS(Channel[ChannelName], TREATAS({"Online[Fake]"}, Channel[ChannelName]), "x", 1) ORDER BY [x]'
    assert invented_refs(q, "contoso") == []


def test_measure_defined_in_the_query_is_allowed():
    q = "DEFINE MEASURE Sales[Margin] = SUM(Sales[SalesAmount]) - SUM(Sales[TotalCost]) EVALUATE ROW(\"m\", Sales[Margin])"
    assert invented_refs(q, "contoso") == []
