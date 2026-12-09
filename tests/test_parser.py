import pytest
from nlp_parser import InputValidatorAndParser

p = InputValidatorAndParser()


@pytest.mark.parametrize("text", ["", "   ", "??? ### 12345", "x" * 501])
def test_invalid_inputs_rejected(text):
    ok, _ = p.validate_input(text)
    assert not ok


def test_input_trimmed():
    assert p.validate_input("  retinal scans  ") == (True, "retinal scans")


def test_slot_extraction():
    r = p.parse_turn("Find image datasets under 15 GB with CC-BY-NC license")
    assert r["modality"] == "image"
    assert r["max_size_gb"] == 15.0
    assert r["license_filter"] == "CC-BY-NC"


def test_reset_detected():
    assert p.parse_turn("Clear filters. Find audio data")["reset_filters"]


def test_explicit_comparison():
    assert p.parse_turn("Compare the first two datasets")["is_comparison"]


def test_commercial_filter_is_not_comparison():
    r = p.parse_turn("Only show datasets for commercial use.")
    assert not r["is_comparison"]
    assert r["license_filter"] == "CC-BY"
    assert r["is_filter_only"]


@pytest.mark.parametrize("text", ["Under 10 GB.", "Only CC0.", "Just tabular ones under 5 GB"])
def test_short_followups_are_filter_only(text):
    assert p.parse_turn(text)["is_filter_only"]


def test_new_topic_is_not_filter_only():
    assert not p.parse_turn("Find climate time-series datasets in tabular format.")["is_filter_only"]


def test_reset_with_new_topic_is_not_filter_only():
    r = p.parse_turn("Clear filters. Find climate time-series datasets in tabular format.")
    assert r["reset_filters"] and not r["is_filter_only"]
