"""Tests for the MAST taxonomy source of truth."""

from __future__ import annotations

from pathlib import Path

from mast_doctor.taxonomy import MAST_TAXONOMY, MASTMode, taxonomy_by_code


def test_all_fourteen_modes_are_enumerated() -> None:
    assert len(MAST_TAXONOMY) == 14
    assert len(taxonomy_by_code()) == 14


def test_mode_enum_matches_reference_codes() -> None:
    assert [entry.code for entry in MAST_TAXONOMY] == [
        MASTMode.FM_1_1.value,
        MASTMode.FM_1_2.value,
        MASTMode.FM_1_3.value,
        MASTMode.FM_1_4.value,
        MASTMode.FM_1_5.value,
        MASTMode.FM_2_1.value,
        MASTMode.FM_2_2.value,
        MASTMode.FM_2_3.value,
        MASTMode.FM_2_4.value,
        MASTMode.FM_2_5.value,
        MASTMode.FM_2_6.value,
        MASTMode.FM_3_1.value,
        MASTMode.FM_3_2.value,
        MASTMode.FM_3_3.value,
    ]


def test_taxonomy_reference_doc_contains_all_modes() -> None:
    doc = Path(__file__).resolve().parents[1] / "docs" / "MAST_TAXONOMY_REFERENCE.md"
    text = doc.read_text(encoding="utf-8")
    for entry in MAST_TAXONOMY:
        assert entry.code in text
        assert entry.title in text
