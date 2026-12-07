import os
import pytest
from src.orchestrator import DatasetDiscoveryOrchestrator


@pytest.fixture
def bot(tmp_path):
    db_file = str(tmp_path / "test_memory.db")
    return DatasetDiscoveryOrchestrator(catalog_path="data/datasets_catalog.json", db_path=db_file)


def test_01_broad_semantic_discovery(bot):
    res = bot.handle_message("s1", "I need datasets for detecting diabetic retinopathy from retinal scans.")
    ids = [r["dataset_id"] for r in res["results"]]
    assert "DS-001" in ids and "DS-002" in ids


def test_02_multiturn_constraint_memory(bot):
    bot.handle_message("s1", "I need datasets for detecting diabetic retinopathy from retinal scans.")
    res = bot.handle_message("s1", "Only show ones under 15 GB with a CC-BY license.")
    ids = [r["dataset_id"] for r in res["results"]]
    assert "DS-001" not in ids  # 35.2 GB excluded
    assert "DS-002" in ids and "DS-003" in ids
    assert res["state"]["max_size_gb"] == 15.0


def test_03_filter_reset_and_domain_switch(bot):
    bot.handle_message("s1", "Only show ones under 15 GB with a CC-BY license.")
    res = bot.handle_message("s1", "Clear filters. Find climate time-series datasets in tabular format.")
    assert res["state"]["max_size_gb"] is None
    assert res["state"]["modality"] == "tabular"
    assert any(r["dataset_id"] == "DS-004" for r in res["results"])


def test_04_followup_comparison_from_memory(bot):
    bot.handle_message("s1", "Find retinal scan datasets for diabetic retinopathy.")
    res = bot.handle_message("s1", "Compare the size and commercial usage rights of the first two datasets.")
    assert "Side-by-Side Comparison" in res["response"]
    assert "DS-001" in res["response"] and "DS-002" in res["response"]


def test_05_overconstrained_fallback(bot):
    res = bot.handle_message("s1", "Find quantum physics audio datasets under 0.01 GB.")
    assert len(res["results"]) == 0
    assert "No datasets matched all combined constraints" in res["response"]


def test_06_negative_empty_and_symbolic_input(bot):
    res_empty = bot.handle_message("s2", "   ")
    res_sym = bot.handle_message("s2", "??? ### 12345")
    assert "Input Validation Notice" in res_empty["response"]
    assert "Input Validation Notice" in res_sym["response"]


def test_07_negative_out_of_domain_query(bot):
    res = bot.handle_message("s3", "Give me a recipe for chocolate chip cookies.")
    assert len(res["results"]) == 0
    assert "No datasets matched" in res["response"]