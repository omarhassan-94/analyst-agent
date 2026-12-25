"""Knowledge base access rules and the analyst's Python sandbox."""
from analyst_agent.app import knowledge
from analyst_agent.app.pytools import run_python, show_table
from analyst_agent.app.writer import clean


def test_active_domain_files_are_readable():
    assert "Contoso" in knowledge.read("contoso", "domains/contoso/domain.md")


def test_other_domains_and_outside_paths_are_refused():
    assert knowledge.read("contoso", "domains/adventureworks/domain.md").startswith("Cannot read")
    assert knowledge.read("contoso", "../README.md").startswith("Cannot read")
    assert knowledge.read("contoso", "domains/contoso/schema_index.json").startswith("Cannot read")


def test_every_domain_has_the_core_files():
    for name in knowledge.DOMAINS:
        paths = {p for p, _ in knowledge.index(name)}
        assert {f"domains/{name}/{f}" for f in ("domain.md", "glossary.md", "quirks.md")} <= paths


def test_sandbox_blocks_files_and_imports():
    out = run_python("open('/etc/passwd')", {})
    assert "Python error" in out
    assert "Python error" in run_python("import os", {})


def test_sandbox_keeps_variables_between_calls():
    scope = {}
    run_python("x = sum([1, 2, 3])", scope)
    assert "6" in run_python("print(x)", scope)


def test_show_table_truncates_long_results():
    text = show_table({"columns": ["n"], "rows": [[i] for i in range(100)]}, limit=5)
    assert "95 more rows" in text


def test_writer_output_is_cleaned_to_the_query():
    assert clean("Here you go:\n```dax\nEVALUATE ROW(\"a\", 1)\n```") == 'EVALUATE ROW("a", 1)'
    assert clean("DEFINE MEASURE T[x] = 1\nEVALUATE ROW(\"a\", [x])").startswith("DEFINE")


def test_writer_skill_references_and_mode(monkeypatch):
    from analyst_agent.app import writer
    refs = writer.references()
    assert {"aggregates", "cohorts", "period_comparison"} <= set(refs)
    assert "EVALUATE" in writer.read_reference("aggregates")
    assert "Unknown reference" in writer.read_reference("nope")
    monkeypatch.setenv("WRITER_MODE", "skill")
    assert writer.skill_mode()
    monkeypatch.setenv("WRITER_MODE", "finetuned")
    assert not writer.skill_mode()
    monkeypatch.setenv("WRITER_MODE", "skill"); monkeypatch.setenv("ANALYST_MODEL", "m/x"); monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    monkeypatch.delenv("WRITER_SKILL_MODEL", raising=False)
    (label, agent), = [w for w in writer.writers() if w[0] == "writer"]
    assert "read_reference" in agent._function_toolset.tools


def test_providers_are_configurable_from_env(monkeypatch):
    from analyst_agent import models
    for k in ("ANALYST_BASE_URL", "ANALYST_API_KEY", "WRITER_BASE_URL", "WRITER_API_KEY", "FALLBACK_WRITER_MODEL",
              "FALLBACK_WRITER_BASE_URL", "FALLBACK_WRITER_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-key"); monkeypatch.setenv("ANALYST_MODEL", "m")
    c = models.analyst_chat()
    assert c.base_url == models.OPENROUTER and c.api_key == "or-key"
    monkeypatch.setenv("ANALYST_BASE_URL", "https://llm.example.com/v1/"); monkeypatch.setenv("ANALYST_API_KEY", "other")
    c = models.analyst_chat()
    assert c.base_url == "https://llm.example.com/v1" and c.api_key == "other"
    assert models.writer_chat().base_url == "https://llm.example.com/v1"      # writer follows the analyst unless set
    monkeypatch.setenv("WRITER_BASE_URL", "http://localhost:8000/v1")
    assert models.writer_chat().base_url == "http://localhost:8000/v1"
    monkeypatch.setenv("FALLBACK_WRITER_MODEL", "big")
    assert models.fallback_writer_chat().base_url == "https://llm.example.com/v1"


def test_every_knowledge_file_has_valid_front_matter():
    """Front matter must be real YAML (editors and GitHub choke on an unquoted ': ' in a value) and carry a description."""
    import pathlib
    yaml = __import__("pytest").importorskip("yaml")
    from analyst_agent.app.knowledge import KNOW, split_front_matter
    for p in KNOW.rglob("*.md"):
        text = p.read_text()
        if text.startswith("---\n"):
            yaml.safe_load(text.split("\n---", 1)[0][4:])
            meta, _ = split_front_matter(text)
            assert meta.get("description") or p.name in ("glossary.md", "analyst_system.md") or "references" in p.parts, p
