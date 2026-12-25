"""Shared memory: lessons are deduplicated, similar solved questions are found, failed-then-fixed handoffs become lesson candidates."""
import pytest

from analyst_agent.app import memory


@pytest.fixture(autouse=True)
def tmp_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "DIR", tmp_path)
    monkeypatch.setattr(memory, "ENABLED", True)


def test_lesson_is_stored_once():
    assert memory.add_lesson("contoso", "Never filter Geography[GeographyType]; sales join city rows only.", "auto")
    assert memory.add_lesson("contoso", "Never filter Geography[GeographyType]: sales join to city rows only.", "auto") is None
    assert len(memory.lessons("contoso")) == 1


def test_lessons_are_scoped_to_their_dataset():
    memory.add_lesson("contoso", "Contoso has no customers.", "analyst")
    memory.add_lesson("all", "State the period you used.", "analyst")
    texts = [r["text"] for r in memory.lessons("adventureworks")]
    assert texts == ["State the period you used."]


def test_lesson_can_be_forgotten():
    row = memory.add_lesson("contoso", "A lesson to forget.", "auto")
    memory.delete_lesson(row["id"])
    assert memory.lessons("contoso") == []


def test_similar_question_is_found_and_unrelated_is_not():
    memory.add_solved("Top 5 product categories by sales in 2012", "contoso", [{"request": "x"}], "answer")
    assert memory.similar_solved("Which 5 product categories sold the most in 2012?", "contoso")
    assert memory.similar_solved("Online sales by country last quarter", "contoso") == []


def test_hint_block_lists_the_working_handoffs():
    memory.add_solved("Sales by channel in 2013", "contoso", [{"request": "Sales by channel"}], "answer")
    block = memory.hint_block(memory.similar_solved("Sales by channel in 2013", "contoso"))
    assert "Handoffs that ran cleanly" in block and "Sales by channel" in block


def test_failed_then_fixed_handoff_is_paired():
    events = [
        {"type": "handoff", "name": "r1", "handoff": {"request": "bad"}},
        {"type": "attempt", "name": "r1", "status": "error", "error": "column missing", "dax": "EVALUATE x"},
        {"type": "query", "name": "r1", "status": "error", "error": "column missing"},
        {"type": "handoff", "name": "r2", "handoff": {"request": "good"}},
        {"type": "query", "name": "r2", "status": "ok"},
    ]
    pairs = memory._pairs(events)
    assert len(pairs) == 1 and pairs[0]["failed"]["request"] == "bad" and pairs[0]["fixed"]["request"] == "good"
