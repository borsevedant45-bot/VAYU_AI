"""
Automated Test Suite for VAYU Evidence Registries:
- data/source_registry.json
- data/policy_registry.json
- data/action_library.json

Validates schema constraints, referential integrity, enums, dates, and safety rules.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pytest


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def load_json(filepath):
    path = REPOSITORY_ROOT / filepath
    if not path.is_file():
        raise FileNotFoundError(f"Missing file: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def is_valid_date(date_str):
    if not isinstance(date_str, str):
        return False
    try:
        datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def validate_source_registry():
    print("Testing data/source_registry.json ...")
    data = load_json("data/source_registry.json")
    assert "sources" in data, "Missing 'sources' list"
    sources = data["sources"]
    assert len(sources) >= 10, f"Expected at least 10 sources, found {len(sources)}"

    source_ids = set()
    valid_types = {
        "statutory_order",
        "government_advisory",
        "standard",
        "peer_reviewed_journal",
        "guideline",
        "methodology",
    }
    valid_statuses = {"drafted", "source-checked", "expert-reviewed"}

    for s in sources:
        sid = s.get("source_id")
        assert sid, "Source missing source_id"
        assert sid not in source_ids, f"Duplicate source_id: {sid}"
        assert re.match(r"^src_[a-z0-9_]+$", sid), f"Invalid source_id format: {sid}"
        source_ids.add(sid)

        assert s.get("title"), f"Source {sid} missing title"
        assert s.get("publisher"), f"Source {sid} missing publisher"
        assert s.get("url") and s["url"].startswith("http"), f"Source {sid} missing valid URL"
        assert s.get("publication_date") is None or is_valid_date(s.get("publication_date")), f"Source {sid} invalid publication_date"
        assert is_valid_date(s.get("access_review_date")), f"Source {sid} invalid access_review_date"
        assert s.get("jurisdiction"), f"Source {sid} missing jurisdiction"
        assert s.get("source_type") in valid_types, f"Source {sid} invalid source_type: {s.get('source_type')}"
        assert s.get("review_status") in valid_statuses, f"Source {sid} invalid review_status: {s.get('review_status')}"
        assert s.get("extracted_reference"), f"Source {sid} missing extracted_reference"

    print(f"  PASS: {len(sources)} sources validated successfully.")
    return source_ids


@pytest.fixture(scope="module")
def valid_source_ids():
    """Validate the source registry once and share only its checked IDs."""
    return validate_source_registry()


def test_source_registry(valid_source_ids):
    assert len(valid_source_ids) >= 10


def test_policy_registry(valid_source_ids):
    print("\nTesting data/policy_registry.json ...")
    data = load_json("data/policy_registry.json")
    assert "policies" in data, "Missing 'policies' list"
    policies = data["policies"]
    assert len(policies) >= 5, f"Expected at least 5 policies, found {len(policies)}"

    policy_ids = set()
    valid_methods = {"automated", "team_entered", "unverified", "team_entered_unverified", "official_source_checked"}
    valid_statuses = {"active", "expired", "unverified", "conditional", "official_source_checked"}

    for p in policies:
        pid = p.get("policy_id")
        assert pid, "Policy missing policy_id"
        assert pid not in policy_ids, f"Duplicate policy_id: {pid}"
        assert re.match(r"^pol_[a-z0-9_]+$", pid), f"Invalid policy_id format: {pid}"
        policy_ids.add(pid)

        assert p.get("title"), f"Policy {pid} missing title"
        assert p.get("issuer"), f"Policy {pid} missing issuer"
        assert p.get("jurisdiction"), f"Policy {pid} missing jurisdiction"
        assert p.get("precedence_level") in [1, 2, 3, 4], f"Policy {pid} invalid precedence_level"
        
        # Check source reference exists
        sid = p.get("source_id")
        assert sid in valid_source_ids, f"Policy {pid} references unknown source_id '{sid}'"

        method = p.get("retrieval_method")
        assert method in valid_methods, f"Policy {pid} invalid retrieval_method: {method}"
        if method == "team_entered":
            meta = p.get("verification_metadata")
            assert meta, f"Policy {pid} with team_entered must have verification_metadata"
            assert meta.get("verified_by"), f"Policy {pid} missing verified_by"
            assert meta.get("verification_source_url"), f"Policy {pid} missing verification_source_url"
            assert is_valid_date(meta.get("transcription_date")), f"Policy {pid} invalid transcription_date"

        assert p.get("status") in valid_statuses, f"Policy {pid} invalid status"
        assert is_valid_date(p.get("effective_start")), f"Policy {pid} invalid effective_start"
        assert p.get("effective_end") is None or is_valid_date(p.get("effective_end")), f"Policy {pid} invalid effective_end"

        app = p.get("applicability")
        assert app, f"Policy {pid} missing applicability block"
        assert "aqi_range" in app or "aqi_categories" in app, f"Policy {pid} missing AQI applicability in applicability"
        assert "affected_entities" in app and len(app["affected_entities"]) > 0, f"Policy {pid} missing affected_entities"
        assert "target_activities" in app and len(app["target_activities"]) > 0, f"Policy {pid} missing target_activities"

        assert p.get("provisions") and len(p["provisions"]) > 0, f"Policy {pid} missing provisions"
        if p["source_id"].startswith(("src_caqm_grap", "src_caqm_advisory", "src_delhi_gazette")):
            assert p["status"] == "unverified", f"Unverified order {pid} must not be marked active"
        if p["source_id"] == "src_ncdc_advisory_2025":
            assert p["status"] == "official_source_checked", f"NCDC policy {pid} source status is not explicit"

    print(f"  PASS: {len(policies)} policies validated successfully.")


def test_action_library(valid_source_ids):
    print("\nTesting data/action_library.json ...")
    data = load_json("data/action_library.json")
    assert "actions" in data, "Missing 'actions' list"
    actions = data["actions"]
    
    count = len(actions)
    print(f"  Action count: {count}")
    assert 20 <= count <= 30, f"Action count must be between 20 and 30, found {count}"

    action_ids = set()
    valid_categories = {"indoor", "outdoor", "transport", "school_community"}
    valid_tiers = {"free", "low_cost", "paid"}
    valid_statuses = {"drafted", "source-checked", "expert-reviewed"}

    category_counts = {}
    review_status_counts = {}

    for a in actions:
        aid = a.get("id")
        assert aid, "Action missing id"
        assert aid not in action_ids, f"Duplicate action id: {aid}"
        assert re.match(r"^act_[a-z0-9_]+$", aid), f"Invalid action id format: {aid}"
        action_ids.add(aid)

        cat = a.get("category")
        assert cat in valid_categories, f"Action {aid} invalid category: {cat}"
        category_counts[cat] = category_counts.get(cat, 0) + 1

        assert a.get("trigger"), f"Action {aid} missing trigger"
        assert a.get("time_condition"), f"Action {aid} missing time_condition"
        assert a.get("suitable_users") and len(a["suitable_users"]) > 0, f"Action {aid} missing suitable_users"
        assert a.get("cost_tier") in valid_tiers, f"Action {aid} invalid cost_tier"
        assert isinstance(a.get("preconditions"), list), f"Action {aid} preconditions must be a list"
        assert isinstance(a.get("exclusions"), list), f"Action {aid} exclusions must be a list"
        assert isinstance(a.get("safety_flags"), list), f"Action {aid} safety_flags must be a list"

        # Check evidence IDs
        ev_ids = a.get("evidence_ids")
        assert ev_ids and len(ev_ids) > 0, f"Action {aid} missing evidence_ids"
        for eid in ev_ids:
            assert eid in valid_source_ids, f"Action {aid} references unknown evidence_id '{eid}'"

        assert a.get("english_text"), f"Action {aid} missing english_text"
        assert a.get("hindi_text"), f"Action {aid} missing hindi_text"
        assert a.get("impact_method"), f"Action {aid} missing impact_method"

        r_stat = a.get("review_status")
        assert r_stat in valid_statuses, f"Action {aid} invalid review_status: {r_stat}"
        review_status_counts[r_stat] = review_status_counts.get(r_stat, 0) + 1
        assert is_valid_date(a.get("review_date")), f"Action {aid} invalid review_date"

        # Safety Check: Indoor actions affecting windows or air purification
        if cat == "indoor":
            flags = a.get("safety_flags", [])
            assert len(flags) > 0, f"Indoor action {aid} must define safety flags"
            text_lower = a.get("english_text", "").lower()
            if "close" in text_lower and "window" in text_lower:
                has_combustion_check = any(
                    "combustion" in f or "carbon_monoxide" in f for f in flags
                )
                assert has_combustion_check, f"Action {aid} advises closing windows without combustion/CO safety flag!"
            if "purifier" in text_lower:
                has_ozone_prohibition = any("ozone" in f for f in flags)
                assert has_ozone_prohibition, f"Purifier action {aid} must include ozone prohibition safety flag!"

    print(f"  Category breakdown: {category_counts}")
    print(f"  Review status breakdown: {review_status_counts}")
    print(f"  PASS: All {count} actions validated with 100% referential integrity and safety rules.")


def main():
    try:
        source_ids = validate_source_registry()
        test_policy_registry(source_ids)
        test_action_library(source_ids)
        print("\n==========================================")
        print("ALL REGISTRY INTEGRITY TESTS PASSED (100%)")
        print("==========================================")
    except AssertionError as e:
        print(f"\nTEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\nUNEXPECTED ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
