"""Tests for SNOMED CT ingestion and the retrieval store.

The fixture builds a small synthetic RF2 Snapshot so the tests are hermetic and
do not depend on a full SNOMED CT release being installed locally.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

from gpt_oss_psychiatry.retrieval.snomed_ct import SnomedCtStore

INGEST_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ingest" / "snomed_ct.py"


def _load_ingest_module():
    spec = importlib.util.spec_from_file_location("snomed_ct_ingest", INGEST_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["snomed_ct_ingest"] = module
    spec.loader.exec_module(module)
    return module


CONCEPTS = """id\teffectiveTime\tactive\tmoduleId\tdefinitionStatusId
366979004\t20220101\t1\t900000000000207008\t900000000000074008
62577008\t20220101\t1\t900000000000207008\t900000000000074008
370143000\t20220101\t1\t900000000000207008\t900000000000074008
41040004\t20220101\t1\t900000000000207008\t900000000000074008
80146002\t20220101\t1\t900000000000207008\t900000000000074008
"""

# typeId 900000000000003001 = Fully Specified Name, 900000000000013009 = Synonym
DESCRIPTIONS = """id\teffectiveTime\tactive\tmoduleId\tconceptId\tlanguageCode\ttypeId\tterm\tcaseSignificanceId
1001\t20220101\t1\t900000000000207008\t366979004\ten\t900000000000003001\tDepressed mood (finding)\t900000000000448009
1002\t20220101\t1\t900000000000207008\t366979004\ten\t900000000000013009\tDepressed mood\t900000000000448009
1003\t20220101\t1\t900000000000207008\t62577008\ten\t900000000000003001\tInsomnia (finding)\t900000000000448009
1004\t20220101\t1\t900000000000207008\t370143000\ten\t900000000000003001\tMajor depressive disorder (disorder)\t900000000000448009
1005\t20220101\t1\t900000000000207008\t41040004\ten\t900000000000003001\tDown syndrome (disorder)\t900000000000448009
1006\t20220101\t1\t900000000000207008\t80146002\ten\t900000000000003001\tAppendectomy (procedure)\t900000000000448009
"""

# typeId 116680003 = IS A
RELATIONSHIPS = """id\teffectiveTime\tactive\tmoduleId\tsourceId\tdestinationId\trelationshipGroup\ttypeId\tcharacteristicTypeId\tmodifierId
2001\t20220101\t1\t900000000000207008\t370143000\t366979004\t0\t116680003\t900000000000011006\t900000000000451002
"""


@pytest.fixture(scope="module")
def snomedct_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build a synthetic SNOMED CT SQLite DB from a minimal RF2 Snapshot."""
    root = tmp_path_factory.mktemp("snomed")
    term_dir = root / "Snapshot" / "Terminology"
    term_dir.mkdir(parents=True)
    (term_dir / "sct2_Concept_Snapshot_TEST_20260301.txt").write_text(CONCEPTS)
    (term_dir / "sct2_Description_Snapshot-en_TEST_20260301.txt").write_text(DESCRIPTIONS)
    (term_dir / "sct2_Relationship_Snapshot_TEST_20260301.txt").write_text(RELATIONSHIPS)

    ingest = _load_ingest_module()
    db_path = root / "snomedct.db"
    ingest.build_db(root / "Snapshot", db_path)
    return db_path


def test_parse_semantic_tag() -> None:
    ingest = _load_ingest_module()
    assert ingest.parse_semantic_tag("Major depressive disorder (disorder)") == "disorder"
    assert ingest.parse_semantic_tag("Depressed mood (finding)") == "finding"
    assert ingest.parse_semantic_tag("No trailing tag") is None


def test_search_finds_depressed_mood(snomedct_db: Path) -> None:
    store = SnomedCtStore(snomedct_db, release="TEST")
    rows = store.search("depressed mood")
    assert any(row["term"] == "Depressed mood" for row in rows)


def test_by_code_returns_description(snomedct_db: Path) -> None:
    store = SnomedCtStore(snomedct_db, release="TEST")
    row = store.by_code("366979004")
    assert row is not None
    assert "Depressed mood" in row["term"]


def test_is_a_relationship(snomedct_db: Path) -> None:
    store = SnomedCtStore(snomedct_db, release="TEST")
    # Major depressive disorder IS A depressed mood in the synthetic hierarchy.
    assert store.is_a("370143000", "366979004")
    assert not store.is_a("366979004", "370143000")


def test_semantic_tags_are_parsed(snomedct_db: Path) -> None:
    store = SnomedCtStore(snomedct_db, release="TEST")
    assert store.semantic_tag("370143000") == "disorder"
    assert store.semantic_tag("366979004") == "finding"
    assert store.semantic_tag("80146002") == "procedure"


def test_search_filters_by_semantic_tag(snomedct_db: Path) -> None:
    """A findings/disorders filter must exclude procedures."""
    store = SnomedCtStore(snomedct_db, release="TEST")
    rows = store.search("appendectomy", semantic_tags=["finding", "disorder"])
    assert rows == []
    rows = store.search("appendectomy", semantic_tags=["procedure"])
    assert any(r["term"].startswith("Appendectomy") for r in rows)
