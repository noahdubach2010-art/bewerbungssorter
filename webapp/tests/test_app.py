"""Unit tests for the Flask web application."""

from __future__ import annotations

import io
import sys
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest

WEBAPP_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = WEBAPP_DIR.parent
for _p in (str(WEBAPP_DIR), str(ROOT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app import (  # noqa: E402
    app,
    clear_dependency_overrides,
    get_dynamodb_table,
    get_rai_service,
    get_s3_client,
    set_dependency_override,
)
from assistant import GeneratedCriterion, GeneratedJobProfile, _sanitized_candidate_view  # noqa: E402
from config import Settings, get_settings  # noqa: E402


def _override_settings() -> Settings:
    return Settings(
        aws_region="eu-central-1",
        s3_bucket_name="test-bucket",
        dynamodb_table_name="test-table",
        gemini_api_key="test-gemini-key",
        gemini_model="gemini-3.8-flash",
        max_upload_mb=1,
        presigned_url_ttl_seconds=300,
    )


@pytest.fixture
def mock_aws():
    s3 = MagicMock()
    s3.list_objects_v2.return_value = {"Contents": [{"Key": "eingang/"}]}
    s3.generate_presigned_url.return_value = "https://s3.example.com/presigned.pdf"

    ddb = MagicMock()
    sample_items = [
        {
            "candidate_id": "id-1",
            "original_filename": "max.pdf",
            "name": "Max Muster",
            "email": "max@example.ch",
            "phone": "+41 79 111 22 33",
            "location": "Bern",
            "skills": ["AWS", "Terraform", "Python"],
            "experience_years": Decimal("5.0"),
            "education": "BSc Informatik",
            "strengths": ["Stark in AWS"],
            "gaps": [],
            "summary": "Top Cloud Engineer.",
            "score": Decimal("92"),
            "category": "top-kandidaten",
            "s3_key": "top-kandidaten/id-1_max.pdf",
            "status": "PROCESSED",
            "created_at": "2026-11-12T10:00:00+00:00",
        },
        {
            "candidate_id": "id-2",
            "original_filename": "erika.pdf",
            "name": "Erika Beispiel",
            "email": "erika@example.ch",
            "phone": "nicht angegeben",
            "location": "Zürich",
            "skills": ["Linux", "Docker"],
            "experience_years": Decimal("2.0"),
            "education": "EFZ Informatik",
            "strengths": ["Linux-Basis"],
            "gaps": ["Kein Terraform"],
            "summary": "Solide Basis.",
            "score": Decimal("64"),
            "category": "nachpruefung",
            "s3_key": "nachpruefung/id-2_erika.pdf",
            "status": "PROCESSED",
            "created_at": "2026-11-12T10:05:00+00:00",
        },
    ]
    ddb.scan.return_value = {"Items": sample_items}
    ddb.query.return_value = {"Items": [sample_items[0]]}
    ddb.get_item.return_value = {"Item": sample_items[0]}

    set_dependency_override(get_settings, _override_settings)
    set_dependency_override(get_s3_client, lambda: s3)
    set_dependency_override(get_dynamodb_table, lambda: ddb)
    yield s3, ddb
    clear_dependency_overrides()


def test_health_endpoint(mock_aws) -> None:
    client = app.test_client()
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_upload_valid_pdf_streams_to_eingang(mock_aws) -> None:
    s3, _ = mock_aws
    client = app.test_client()
    res = client.post(
        "/api/upload",
        data={"files": (io.BytesIO(b"%PDF-1.7\nhello"), "lebenslauf.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    body = res.get_json()
    assert len(body["uploaded"]) == 1
    assert body["uploaded"][0]["s3_key"].startswith("eingang/")
    assert body["uploaded"][0]["s3_key"].endswith("_lebenslauf.pdf")
    s3.upload_fileobj.assert_called_once()


def test_upload_rejects_non_pdf_header(mock_aws) -> None:
    client = app.test_client()
    res = client.post(
        "/api/upload",
        data={"files": (io.BytesIO(b"<html>not a pdf</html>"), "fake.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 400


def test_upload_rejects_non_pdf_extension(mock_aws) -> None:
    client = app.test_client()
    res = client.post(
        "/api/upload",
        data={"files": (io.BytesIO(b"PK\x03\x04"), "cv.docx")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 400


def test_list_candidates_filters_by_category_and_search(mock_aws) -> None:
    client = app.test_client()
    res_all = client.get("/api/candidates?search=Terraform")
    assert res_all.status_code == 200
    assert res_all.get_json()["count"] == 1
    assert res_all.get_json()["candidates"][0]["name"] == "Max Muster"

    res_cat = client.get("/api/candidates?category=top-kandidaten")
    assert res_cat.status_code == 200
    assert res_cat.get_json()["count"] == 1


def test_presigned_pdf_url(mock_aws) -> None:
    s3, _ = mock_aws
    client = app.test_client()
    res = client.get("/api/candidates/id-1/pdf")
    assert res.status_code == 200
    assert res.get_json()["url"] == "https://s3.example.com/presigned.pdf"
    s3.generate_presigned_url.assert_called_once()


def test_stats_endpoint(mock_aws) -> None:
    client = app.test_client()
    res = client.get("/api/stats")
    assert res.status_code == 200
    data = res.get_json()
    assert data["counts"]["total"] == 2
    assert data["counts"]["top-kandidaten"] == 1
    assert data["counts"]["nachpruefung"] == 1
    assert data["counts"]["eingang"] == 0
    assert data["average_score"] == 78.0


def test_profile_presets_and_save(mock_aws) -> None:
    s3, _ = mock_aws
    s3.get_object.side_effect = FileNotFoundError("not yet created")
    client = app.test_client()

    presets = client.get("/api/profile/presets")
    assert presets.status_code == 200
    assert len(presets.get_json()["presets"]) >= 5

    active = client.get("/api/profile")
    assert active.status_code == 200
    assert active.get_json()["job_title"] == "Cloud / DevOps Engineer"

    saved = client.put(
        "/api/profile",
        json={
            "job_title": "Buchhalter:in",
            "custom_description": "Finanzbuchhaltung und Abschluesse",
            "criteria": [
                {"type": "Zertifikat", "label": "Fachausweis Finanz- und Rechnungswesen", "priority": "Muss"}
            ],
        },
    )
    assert saved.status_code == 200
    assert saved.get_json()["profile"]["job_title"] == "Buchhalter:in"
    s3.put_object.assert_called_once()


def test_upload_bundle_multiple_pdfs_as_one_profile(mock_aws) -> None:
    s3, _ = mock_aws
    client = app.test_client()
    res = client.post(
        "/api/upload",
        data={
            "bundle": "true",
            "files": [
                (io.BytesIO(b"%PDF-1.7\nAnschreiben"), "anschreiben.pdf"),
                (io.BytesIO(b"%PDF-1.7\nLebenslauf"), "lebenslauf.pdf"),
            ],
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    body = res.get_json()
    assert len(body["uploaded"]) == 1
    assert body["uploaded"][0]["documents_count"] == 2
    assert body["uploaded"][0]["s3_key"].startswith("eingang/")
    assert body["uploaded"][0]["s3_key"].endswith("_bundle.json")
    assert s3.upload_fileobj.call_count == 2
    s3.put_object.assert_called_once()


def test_compliance_endpoint(mock_aws) -> None:
    s3, _ = mock_aws
    s3.get_object.side_effect = FileNotFoundError("default")
    client = app.test_client()
    res = client.get("/api/compliance")
    assert res.status_code == 200
    body = res.get_json()
    assert body["store_flag"] is False
    assert body["no_model_training"] is True
    assert body["prompt_injection_shield"] is True
    assert body["human_in_the_loop"] is True
    assert body["bias_free_mode"] is True


def test_human_in_the_loop_patch_candidate(mock_aws) -> None:
    _, ddb = mock_aws
    updated_record = {
        "candidate_id": "id-1",
        "name": "Max Muster",
        "score": Decimal("85"),
        "ai_score": Decimal("92"),
        "category": "top-kandidaten",
        "human_status": "Interview",
        "skills": ["AWS", "Terraform", "Kubernetes"],
        "human_notes": "Gutes Telefonat geführt.",
        "human_reviewed": True,
    }
    ddb.update_item.return_value = {"Attributes": updated_record}

    client = app.test_client()
    res = client.patch(
        "/api/candidates/id-1",
        json={
            "human_status": "Interview",
            "score": 85,
            "skills": ["AWS", "Terraform", "Kubernetes"],
            "human_notes": "Gutes Telefonat geführt.",
        },
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "updated"
    assert body["candidate"]["human_status"] == "Interview"
    assert body["candidate"]["score"] == 85
    ddb.update_item.assert_called_once()

    bad_status = client.patch("/api/candidates/id-1", json={"human_status": "Ungueltig/Status"})
    assert bad_status.status_code == 400

    bad_score = client.patch("/api/candidates/id-1", json={"score": 150})
    assert bad_score.status_code == 422


def test_re_evaluate_candidate_queues_eingang(mock_aws) -> None:
    s3, ddb = mock_aws
    s3.get_object.return_value = {"Body": io.BytesIO(b"%PDF-1.7\nMock PDF")}
    ddb.update_item.return_value = {"Attributes": {"candidate_id": "id-1", "status": "ANALYZING"}}

    client = app.test_client()
    res = client.post("/api/candidates/id-1/re-evaluate")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "QUEUED"
    assert data["s3_key"].startswith("eingang/id-1_")
    s3.upload_fileobj.assert_called_once()


def test_list_candidates_filters_and_sorts(mock_aws) -> None:
    client = app.test_client()
    res_exp = client.get("/api/candidates?sort=experience")
    assert res_exp.status_code == 200
    cands = res_exp.get_json()["candidates"]
    assert cands[0]["experience_years"] >= cands[1]["experience_years"]

    res_status = client.get("/api/candidates?human_status=Interview")
    assert res_status.status_code == 200
    assert res_status.get_json()["count"] == 0


def test_rai_endpoints_with_mocked_service(mock_aws) -> None:
    s3, _ = mock_aws
    s3.get_object.side_effect = FileNotFoundError("default")
    captured = {}

    def fake_gen_profile(prompt: str, **kwargs):
        captured["gen_prompt"] = prompt
        return GeneratedJobProfile(
            job_title="Polymechaniker EFZ",
            custom_description="CNC-Fertigung",
            criteria=[GeneratedCriterion(type="Zertifikat", label="Polymechaniker EFZ", priority="Muss")],
            job_ad_draft="Wir suchen eine/n Polymechaniker:in EFZ.",
        )

    def fake_cand_help(candidate, profile, **kwargs):
        captured["anonymize"] = kwargs.get("anonymize")
        captured["candidate_name"] = candidate.get("name")
        return "1. Beschreiben Sie Ihre AWS-Architektur."

    def fake_pool_chat(candidates, profile, **kwargs):
        captured["pool_count"] = len(candidates)
        return "Max Muster führt das Ranking an."

    set_dependency_override(
        get_rai_service,
        lambda: {
            "generate_profile": fake_gen_profile,
            "candidate_help": fake_cand_help,
            "pool_chat": fake_pool_chat,
        },
    )

    client = app.test_client()
    r1 = client.post("/api/assistant/generate-profile", json={"prompt": "Polymechaniker CNC"})
    assert r1.status_code == 200
    assert r1.get_json()["profile"]["job_title"] == "Polymechaniker EFZ"

    r2 = client.post(
        "/api/assistant/candidate-help",
        json={"candidate_id": "id-1", "mode": "interview_questions", "anonymize": True},
    )
    assert r2.status_code == 200
    assert "AWS" in r2.get_json()["answer"]
    assert captured["anonymize"] is True

    r3 = client.post(
        "/api/assistant/pool-chat",
        json={"question": "Wer ist am besten geeignet?", "category": "all", "anonymize": False},
    )
    assert r3.status_code == 200
    assert r3.get_json()["analyzed_candidates"] == 2
    assert "Max Muster" in r3.get_json()["answer"]


def test_local_demo_dynamodb_update_item(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import scripts.run_local_demo as demo

    monkeypatch.setattr(demo, "LOCAL_ROOT", tmp_path)
    monkeypatch.setattr(demo, "LOCAL_S3_DIR", tmp_path / "s3")
    monkeypatch.setattr(demo, "LOCAL_DDB_FILE", tmp_path / "dynamodb.json")

    table = demo.LocalDynamoDBTable()
    table.put_item(
        Item={
            "candidate_id": "cand-1",
            "name": "Test Person",
            "score": 70,
            "category": "nachpruefung",
            "human_status": "KI-Vorschlag",
        }
    )

    resp = table.update_item(
        Key={"candidate_id": "cand-1"},
        UpdateExpression="SET #f0 = :v0, #f1 = :v1",
        ExpressionAttributeNames={"#f0": "human_status", "#f1": "score"},
        ExpressionAttributeValues={":v0": "Interview", ":v1": 84},
    )
    assert resp["Attributes"]["human_status"] == "Interview"
    assert resp["Attributes"]["score"] == 84

    fetched = table.get_item(Key={"candidate_id": "cand-1"})["Item"]
    assert fetched["human_status"] == "Interview"
    assert fetched["score"] == 84


def test_sanitized_candidate_view_redacts_pii_across_all_fields() -> None:
    candidate = {
        "candidate_id": "id-99",
        "name": "Lukas Meier",
        "email": "lukas.meier@cloudmail.ch",
        "phone": "+41 79 444 55 66",
        "location": "Solothurn",
        "headline": "Lukas Meier · Cloud Engineer",
        "summary": "Lukas Meier bringt 6 Jahre Erfahrung mit. Kontakt: lukas.meier@cloudmail.ch.",
        "score_rationale": "Lukas erfüllt alle Kriterien.",
        "strengths": ["Herr Meier beherrscht AWS."],
        "gaps": ["Keine Lücke bei Lukas."],
        "human_notes": "Rückruf an +41 79 444 55 66 geplant.",
        "work_history": [{"role": "Engineer", "company": "Acme", "period": "2020-2026", "highlights": "Lukas leitete Migration."}],
        "criteria_matches": [{"criterion": "AWS", "priority": "Muss", "status": "erfüllt", "evidence": "Meier setzte VPC auf."}],
    }
    redacted = _sanitized_candidate_view(candidate, anonymize=True, alias="Kandidat:in")
    serialized = str(redacted)
    assert "Lukas" not in serialized
    assert "Meier" not in serialized
    assert "lukas.meier@cloudmail.ch" not in serialized
    assert "+41 79 444 55 66" not in serialized
    assert redacted["name"] == "Kandidat:in"
    assert redacted["location"] == "[Anonymisiert]"


def test_re_evaluate_old_candidate_strips_uuid_prefix_and_patch_empty_payload(mock_aws) -> None:
    s3, ddb = mock_aws
    uid = "f80980bd-6457-4f64-9e92-99cf8cfa30af"
    ddb.get_item.return_value = {
        "Item": {
            "candidate_id": uid,
            "original_filename": "01_top_kandidat_lukas_meier.pdf",
            "s3_key": f"top-kandidaten/{uid}_01_top_kandidat_lukas_meier.pdf",
            "score": Decimal("95"),
            "category": "top-kandidaten",
        }
    }
    s3.get_object.return_value = {"Body": io.BytesIO(b"%PDF-1.7\nMock")}

    client = app.test_client()
    res = client.post(f"/api/candidates/{uid}/re-evaluate")
    assert res.status_code == 200
    assert res.get_json()["s3_key"] == f"eingang/{uid}_01_top_kandidat_lukas_meier.pdf"

    empty_patch = client.patch(f"/api/candidates/{uid}", json={})
    assert empty_patch.status_code == 200
    assert empty_patch.get_json()["status"] == "unchanged"
    assert empty_patch.get_json()["candidate"]["candidate_id"] == uid

    dedup_patch = client.patch(f"/api/candidates/{uid}", json={"skills": ["AWS", "aws", "Terraform", " "]})
    assert dedup_patch.status_code == 200
    update_vals = ddb.update_item.call_args.kwargs["ExpressionAttributeValues"]
    assert ["AWS", "Terraform"] in update_vals.values()


def test_advanced_candidate_filters_and_sorting(mock_aws) -> None:
    _, ddb = mock_aws
    rich_items = [
        {
            "candidate_id": "c-1",
            "name": "Zoe Top",
            "email": "zoe@example.ch",
            "location": "Zürich",
            "score": Decimal("91"),
            "experience_years": Decimal("6.0"),
            "category": "top-kandidaten",
            "human_status": "Interview",
            "human_reviewed": True,
            "starred": True,
            "hr_rating": Decimal("5"),
            "prompt_injection_detected": False,
            "criteria_matches": [
                {"criterion": "AWS", "priority": "Muss", "status": "erfüllt"},
                {"criterion": "Terraform", "priority": "Muss", "status": "erfüllt"},
            ],
            "skills": ["AWS", "Terraform"],
            "status": "PROCESSED",
            "created_at": "2026-11-12T10:00:00+00:00",
        },
        {
            "candidate_id": "c-2",
            "name": "Anna Review",
            "email": "anna@example.ch",
            "location": "Bern",
            "score": Decimal("68"),
            "experience_years": Decimal("2.5"),
            "category": "nachpruefung",
            "human_status": "KI-Vorschlag",
            "human_reviewed": False,
            "starred": False,
            "hr_rating": Decimal("2"),
            "prompt_injection_detected": True,
            "criteria_matches": [
                {"criterion": "AWS", "priority": "Muss", "status": "teilweise"},
            ],
            "skills": ["Python"],
            "status": "PROCESSED",
            "created_at": "2026-11-12T11:00:00+00:00",
        },
    ]
    ddb.scan.return_value = {"Items": rich_items}

    client = app.test_client()

    assert client.get("/api/candidates?min_score=80").get_json()["count"] == 1
    assert client.get("/api/candidates?min_experience=3").get_json()["count"] == 1
    assert client.get("/api/candidates?only_starred=true").get_json()["candidates"][0]["candidate_id"] == "c-1"
    assert client.get("/api/candidates?only_unreviewed=true").get_json()["candidates"][0]["candidate_id"] == "c-2"
    assert client.get("/api/candidates?only_injection_warnings=true").get_json()["candidates"][0]["candidate_id"] == "c-2"
    assert client.get("/api/candidates?must_criteria_met=true").get_json()["candidates"][0]["candidate_id"] == "c-1"

    by_name = client.get("/api/candidates?sort=name").get_json()["candidates"]
    assert [c["name"] for c in by_name] == ["Anna Review", "Zoe Top"]

    by_rating = client.get("/api/candidates?sort=rating").get_json()["candidates"]
    assert [c["candidate_id"] for c in by_rating] == ["c-1", "c-2"]

    assert client.get("/api/candidates?min_score=101").status_code == 422
    assert client.get("/api/candidates?min_experience=-1").status_code == 422


def test_patch_star_rating_scorecard_and_activity_log(mock_aws) -> None:
    _, ddb = mock_aws
    ddb.update_item.return_value = {
        "Attributes": {
            "candidate_id": "id-1",
            "starred": True,
            "hr_rating": 5,
            "scorecard": {"fachlich": 5, "praxis": 4},
            "activity_log": [{"timestamp": "2026-11-13T10:00:00Z", "actor": "Recruiting-Team", "action": "Als Favorit markiert"}],
        }
    }

    client = app.test_client()
    res = client.patch(
        "/api/candidates/id-1",
        json={
            "starred": True,
            "hr_rating": 5,
            "scorecard": {"fachlich": 5, "praxis": 4},
            "interviewer_name": "HR Lead",
        },
    )
    assert res.status_code == 200
    update_vals = ddb.update_item.call_args.kwargs["ExpressionAttributeValues"]
    assert True in update_vals.values()
    assert 5 in update_vals.values()
    assert {"fachlich": 5, "praxis": 4} in update_vals.values()

    assert client.patch("/api/candidates/id-1", json={"hr_rating": 6}).status_code == 422
    assert client.patch("/api/candidates/id-1", json={"scorecard": {"fachlich": 9}}).status_code == 400


def test_bulk_patch_candidates(mock_aws) -> None:
    _, ddb = mock_aws
    ddb.get_item.side_effect = [
        {"Item": {"candidate_id": "id-1", "human_status": "KI-Vorschlag"}},
        {},
    ]
    ddb.update_item.return_value = {
        "Attributes": {"candidate_id": "id-1", "human_status": "Interview", "category": "top-kandidaten"}
    }

    client = app.test_client()
    res = client.post(
        "/api/candidates/bulk-patch",
        json={"candidate_ids": ["id-1", "missing-id"], "human_status": "Interview", "category": "top-kandidaten"},
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["updated_count"] == 1
    assert body["not_found"] == ["missing-id"]

    assert client.post("/api/candidates/bulk-patch", json={"candidate_ids": ["id-1"]}).status_code == 400
    assert client.post("/api/candidates/bulk-patch", json={"candidate_ids": ["id-1"], "human_status": "Bad"}).status_code == 400
    assert client.post("/api/candidates/bulk-patch", json={"candidate_ids": [], "human_status": "Interview"}).status_code == 422


def test_export_candidates_csv_and_anonymization(mock_aws) -> None:
    _, ddb = mock_aws
    ddb.scan.return_value = {
        "Items": [
            {
                "candidate_id": "id-1",
                "name": "Lukas Meier",
                "email": "lukas.meier@example.ch",
                "location": "Solothurn",
                "score": Decimal("95"),
                "ai_score": Decimal("95"),
                "category": "top-kandidaten",
                "human_status": "Interview",
                "hr_rating": Decimal("5"),
                "starred": True,
                "experience_years": Decimal("6.0"),
                "evaluated_role": "Cloud Engineer",
                "skills": ["AWS", "Terraform"],
                "summary": "Lukas Meier überzeugt mit AWS.",
                "human_notes": "=CMD() Testnotiz",
                "status": "PROCESSED",
                "created_at": "2026-11-12T10:00:00+00:00",
            }
        ]
    }

    client = app.test_client()
    res = client.get("/api/candidates/export")
    assert res.status_code == 200
    assert "text/csv" in res.headers["Content-Type"]
    text = res.data.decode("utf-8-sig")
    assert "Lukas Meier" in text
    assert "'=CMD() Testnotiz" in text

    res_anon = client.get("/api/candidates/export?anonymize=true")
    assert res_anon.status_code == 200
    anon_text = res_anon.data.decode("utf-8-sig")
    assert "Lukas Meier" not in anon_text
    assert "lukas.meier@example.ch" not in anon_text
    assert "Kandidat #1" in anon_text


def test_enriched_stats_and_colorful_ui_rendering(mock_aws) -> None:
    client = app.test_client()
    stats = client.get("/api/stats").get_json()
    assert stats["status_counts"]["KI-Vorschlag"] == 2
    assert stats["score_distribution"]["top"] == 1
    assert stats["score_distribution"]["review"] == 1
    assert stats["average_experience"] == 3.5
    assert len(stats["top_skills"]) == 5

    home = client.get("/")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    assert "bg-black" not in html
    assert "Kanban-Pipeline" in html
    assert "CSV Export" in html
    assert "Pipeline-Health" in html
    assert "PDF-Vorschau" in html
    assert "Interview-Scorecard" in html
    assert "stat-eingang" in html


def test_local_demo_patch_bulk_export_and_stats_roundtrip(tmp_path, monkeypatch) -> None:
    """Exercise endpoints end-to-end against scripts/run_local_demo.py LocalDynamoDBTable & LocalS3Client."""
    import scripts.run_local_demo as demo

    local_root = tmp_path / ".local_demo"
    local_s3 = local_root / "s3"
    local_ddb = local_root / "dynamodb.json"
    monkeypatch.setattr(demo, "LOCAL_ROOT", local_root)
    monkeypatch.setattr(demo, "LOCAL_S3_DIR", local_s3)
    monkeypatch.setattr(demo, "LOCAL_DDB_FILE", local_ddb)

    table = demo.LocalDynamoDBTable()
    s3 = demo.LocalS3Client(ddb_table=table, trigger_lambda=False)

    table.put_item(
        Item={
            "candidate_id": "cand-demo-1",
            "name": "Elena Vogt",
            "email": "elena@example.ch",
            "score": 91,
            "category": "top-kandidaten",
            "status": "PROCESSED",
            "human_status": "KI-Vorschlag",
            "experience_years": Decimal("6.0"),
            "skills": ["Python", "AWS", "Terraform"],
            "criteria_matches": [
                {"criterion": "Cloud", "priority": "Muss", "status": "erfüllt", "note": "AWS"}
            ],
            "s3_key": "top-kandidaten/cand-demo-1/cv.pdf",
            "documents": [
                {
                    "filename": "cv.pdf",
                    "doc_type": "Lebenslauf",
                    "s3_key": "top-kandidaten/cand-demo-1/cv.pdf",
                }
            ],
        }
    )
    table.put_item(
        Item={
            "candidate_id": "cand-demo-2",
            "name": "Timon Roth",
            "email": "timon@example.ch",
            "score": 68,
            "category": "nachpruefung",
            "status": "PROCESSED",
            "human_status": "KI-Vorschlag",
            "experience_years": Decimal("2.5"),
            "skills": ["Python", "Docker"],
            "criteria_matches": [
                {"criterion": "Cloud", "priority": "Muss", "status": "nicht erfüllt", "note": "Wenig"}
            ],
            "s3_key": "nachpruefung/cand-demo-2/cv.pdf",
        }
    )

    s3.put_object(
        Bucket="test-bucket",
        Key="top-kandidaten/cand-demo-1/cv.pdf",
        Body=b"%PDF-1.4\nElena Vogt",
    )
    s3.put_object(
        Bucket="test-bucket",
        Key="nachpruefung/cand-demo-2/cv.pdf",
        Body=b"%PDF-1.4\nTimon Roth",
    )

    set_dependency_override(get_settings, _override_settings)
    set_dependency_override(get_s3_client, lambda: s3)
    set_dependency_override(get_dynamodb_table, lambda: table)
    try:
        client = app.test_client()

        res = client.patch(
            "/api/candidates/cand-demo-1",
            json={
                "starred": True,
                "hr_rating": 5,
                "scorecard": {"fachlich": 5, "praxis": 5, "kommunikation": 4, "kultur_fit": 5},
                "human_status": "Interview",
                "human_notes": "Sehr starkes Profil",
            },
        )
        assert res.status_code == 200
        cand1 = res.get_json()["candidate"]
        assert cand1["starred"] is True
        assert cand1["hr_rating"] == 5
        assert cand1["scorecard"]["fachlich"] == 5
        assert len(cand1["activity_log"]) == 5

        res_star = client.get("/api/candidates?only_starred=true&must_criteria_met=true")
        assert res_star.status_code == 200
        assert [c["candidate_id"] for c in res_star.get_json()["candidates"]] == ["cand-demo-1"]

        res_bulk = client.post(
            "/api/candidates/bulk-patch",
            json={
                "candidate_ids": ["cand-demo-1", "cand-demo-2", "nonexistent-id"],
                "human_status": "Vorauswahl",
                "category": "top-kandidaten",
            },
        )
        assert res_bulk.status_code == 200
        bulk_data = res_bulk.get_json()
        assert bulk_data["updated_count"] == 2
        assert len(bulk_data["updated"]) == 2
        assert bulk_data["not_found"] == ["nonexistent-id"]
        assert client.get("/api/candidates/cand-demo-2").get_json()["category"] == "top-kandidaten"

        stats = client.get("/api/stats").get_json()
        assert stats["starred_count"] == 1
        assert stats["status_counts"]["Vorauswahl"] == 2
        assert stats["human_reviewed_count"] == 2
        assert any(s["skill"] == "Python" and s["count"] == 2 for s in stats["top_skills"])

        csv_res = client.get("/api/candidates/export?anonymize=true")
        assert csv_res.status_code == 200
        csv_body = csv_res.data.decode("utf-8-sig")
        assert "Elena Vogt" not in csv_body
        assert "elena@example.ch" not in csv_body
        assert "Kandidat #1" in csv_body
    finally:
        clear_dependency_overrides()


def test_blind_mode_location_redaction_and_export(tmp_path, monkeypatch):
    """Stadt-/Ortsnamen in location werden in Blind-Mode-Views und CSV-Export redigiert."""
    import scripts.run_local_demo as demo

    local_root = tmp_path / ".local_demo"
    monkeypatch.setattr(demo, "LOCAL_ROOT", local_root)
    monkeypatch.setattr(demo, "LOCAL_S3_DIR", local_root / "s3")
    monkeypatch.setattr(demo, "LOCAL_DDB_FILE", local_root / "dynamodb.json")

    table = demo.LocalDynamoDBTable()
    s3 = demo.LocalS3Client(ddb_table=table, trigger_lambda=False)
    table.put_item(
        Item={
            "candidate_id": "cand-loc-1",
            "name": "Lukas Meier",
            "email": "lukas@example.ch",
            "phone": "+41 79 111 22 33",
            "location": "Solothurn, Schweiz",
            "summary": "Cloud Engineer aus Solothurn mit Erfahrung bei Helvetia Cloud AG in Zürich.",
            "work_history": [
                {"role": "Cloud Engineer", "company": "Helvetia Cloud AG (Zürich)", "period": "2022 - 2025"}
            ],
            "score": 91,
            "category": "top-kandidaten",
            "status": "PROCESSED",
            "human_status": "KI-Vorschlag",
            "experience_years": Decimal("6"),
            "skills": ["AWS", "Terraform"],
            "s3_key": "top-kandidaten/cand-loc-1/cv.pdf",
        }
    )

    set_dependency_override(get_settings, _override_settings)
    set_dependency_override(get_s3_client, lambda: s3)
    set_dependency_override(get_dynamodb_table, lambda: table)
    try:
        client = app.test_client()
        res = client.get("/api/candidates/export?anonymize=true")
        assert res.status_code == 200
        body = res.data.decode("utf-8-sig")
        assert "Lukas" not in body
        assert "Meier" not in body
        assert "Solothurn" not in body
        assert "Helvetia" not in body
        assert "lukas@example.ch" not in body
    finally:
        clear_dependency_overrides()


def test_patch_unchanged_fields_do_not_spam_activity_log(tmp_path, monkeypatch):
    """Unveränderte Default-Felder (hr_rating=0, scorecard={}) erzeugen keine Fake-Audit-Einträge."""
    import scripts.run_local_demo as demo

    local_root = tmp_path / ".local_demo"
    monkeypatch.setattr(demo, "LOCAL_ROOT", local_root)
    monkeypatch.setattr(demo, "LOCAL_S3_DIR", local_root / "s3")
    monkeypatch.setattr(demo, "LOCAL_DDB_FILE", local_root / "dynamodb.json")

    table = demo.LocalDynamoDBTable()
    s3 = demo.LocalS3Client(ddb_table=table, trigger_lambda=False)
    table.put_item(
        Item={
            "candidate_id": "cand-audit-1",
            "name": "Nina Weber",
            "score": 78,
            "category": "nachpruefung",
            "status": "PROCESSED",
            "human_status": "KI-Vorschlag",
            "s3_key": "nachpruefung/cand-audit-1/cv.pdf",
        }
    )

    set_dependency_override(get_settings, _override_settings)
    set_dependency_override(get_s3_client, lambda: s3)
    set_dependency_override(get_dynamodb_table, lambda: table)
    try:
        client = app.test_client()
        res1 = client.patch(
            "/api/candidates/cand-audit-1",
            json={
                "human_status": "KI-Vorschlag",
                "category": "nachpruefung",
                "score": 78,
                "human_notes": "Erste Notiz",
                "hr_rating": 0,
                "scorecard": {},
            },
        )
        assert res1.status_code == 200
        log1 = res1.get_json()["candidate"]["activity_log"]
        assert len(log1) == 1
        assert log1[0]["action"] == "Interne Recruiter-Notizen gespeichert"

        res2 = client.patch(
            "/api/candidates/cand-audit-1",
            json={
                "human_status": "KI-Vorschlag",
                "category": "nachpruefung",
                "score": 78,
                "human_notes": "Erste Notiz",
                "hr_rating": 0,
                "scorecard": {},
            },
        )
        assert res2.status_code == 200
        assert len(res2.get_json()["candidate"]["activity_log"]) == 1
    finally:
        clear_dependency_overrides()


def test_local_demo_presigned_pdf_serving_and_traversal_guard(tmp_path, monkeypatch):
    """LocalS3Client gibt relative /local-s3/ URL zurück und schützt vor Path-Traversal."""
    import scripts.run_local_demo as demo

    local_root = tmp_path / ".local_demo"
    monkeypatch.setattr(demo, "LOCAL_ROOT", local_root)
    monkeypatch.setattr(demo, "LOCAL_S3_DIR", local_root / "s3")
    monkeypatch.setattr(demo, "LOCAL_DDB_FILE", local_root / "dynamodb.json")

    local_app = demo.create_local_app()
    set_dependency_override(get_settings, _override_settings)
    try:
        client = local_app.test_client()
        table = demo.LocalDynamoDBTable()
        s3 = demo.LocalS3Client(ddb_table=table, trigger_lambda=False)
        s3.put_object(
            Bucket="local-bewerbungen-bucket",
            Key="top-kandidaten/cand-pdf-1/cv.pdf",
            Body=b"%PDF-1.4\nDemo CV",
        )
        table.put_item(
            Item={
                "candidate_id": "cand-pdf-1",
                "name": "Max Muster",
                "score": 88,
                "category": "top-kandidaten",
                "status": "PROCESSED",
                "s3_key": "top-kandidaten/cand-pdf-1/cv.pdf",
                "documents": [{"filename": "cv.pdf", "s3_key": "top-kandidaten/cand-pdf-1/cv.pdf"}],
            }
        )

        pdf_meta = client.get("/api/candidates/cand-pdf-1/pdf")
        assert pdf_meta.status_code == 200
        url = pdf_meta.get_json()["url"]
        assert url.startswith("/local-s3/")

        pdf_bytes = client.get(url)
        assert pdf_bytes.status_code == 200
        assert pdf_bytes.data.startswith(b"%PDF-1.4")

        traversal = client.get("/local-s3/..%2Fdynamodb.json")
        assert traversal.status_code in (403, 404)
    finally:
        clear_dependency_overrides()


def test_static_frontend_has_no_broken_tailwind_v4_or_monochrome_classes():
    """Keine Tailwind-v4-only Shadow/Blur-Klassen, keine Schwarz-Weiss-Klassen, keine fehlenden DOM-IDs."""
    import re

    root = Path(__file__).resolve().parents[1]
    html = (root / "templates" / "index.html").read_text(encoding="utf-8")
    js = (root / "static" / "app.js").read_text(encoding="utf-8")

    assert not re.findall(r"\b(?:shadow-2?xs|backdrop-blur-xs|drop-shadow-2?xs)\b", html + "\n" + js)
    assert not re.findall(r"\b(?:bg-black|text-black|border-black|accent-black|neutral-\d+)\b", html + "\n" + js)

    html_ids = set(re.findall(r"\bid=\"([^\"]+)\"", html))
    js_ids = set(re.findall(r"document\.getElementById\(\"([^\"]+)\"\)", js))
    assert not (js_ids - html_ids)


def test_clean_plain_text_strips_markdown_and_hashtags_but_preserves_csharp() -> None:
    from assistant import clean_plain_text

    raw = (
        "### **Cloud & .NET Engineer**\n"
        "---\n"
        "- Erfahrung mit **C#**, `F#` und __AWS__\n"
        "* Kenntnisse in Terraform #Cloud #Recruiting #DevOps_CH\n"
        "#### Anforderungen\n"
        "Sauberer Klartext."
    )
    cleaned = clean_plain_text(raw)
    assert "###" not in cleaned
    assert "####" not in cleaned
    assert "**" not in cleaned
    assert "__" not in cleaned
    assert "`" not in cleaned
    assert "---" not in cleaned
    assert "#Cloud" not in cleaned
    assert "#Recruiting" not in cleaned
    assert "#DevOps_CH" not in cleaned
    assert "C#" in cleaned
    assert "F#" in cleaned
    assert "• Erfahrung mit C#, F# und AWS" in cleaned
    assert clean_plain_text("") == ""


def test_parse_and_clean_generated_profile_normalizes_and_deduplicates() -> None:
    import json
    from assistant import _parse_and_clean_generated_profile

    payload = {
        "job_title": "## **Senior Cloud Engineer** #Hiring",
        "custom_description": "Aufbau moderner **Cloud-Plattformen** mit `Terraform` #AWS",
        "criteria": [
            {"type": "Fachkompetenz", "label": "**AWS** & C#", "priority": "Must-Have"},
            {"type": "Skill", "label": "aws & c#", "priority": "Wunsch"},
            {"type": "Sprachkenntnisse", "label": "Deutsch C1", "priority": "Pflicht"},
            {"type": "Ausbildung", "label": "Informatik EFZ", "priority": "Nice-to-have"},
            {"type": "Soft Skill", "label": "Teamfähigkeit", "priority": "Wunsch"},
            {"type": "Skill", "label": "", "priority": "Muss"},
        ],
        "job_ad_draft": "### Über uns\n**Wir suchen dich!**\n- AWS\n#Jobs #Cloud",
    }
    fenced = "```json\n" + json.dumps(payload, ensure_ascii=False) + "\n```"
    profile = _parse_and_clean_generated_profile(fenced)

    assert profile.job_title == "Senior Cloud Engineer"
    assert "**" not in profile.custom_description
    assert "#AWS" not in profile.custom_description
    assert len(profile.criteria) == 4
    assert profile.criteria[0].type == "Skill"
    assert profile.criteria[0].label == "AWS & C#"
    assert profile.criteria[0].priority == "Muss"
    assert profile.criteria[1].type == "Sprache"
    assert profile.criteria[1].priority == "Muss"
    assert profile.criteria[2].type == "Zertifikat"
    assert profile.criteria[2].priority == "Bonus"
    assert profile.criteria[3].type == "Präferenz"
    assert "###" not in profile.job_ad_draft
    assert "#Jobs" not in profile.job_ad_draft
    assert "**" not in profile.job_ad_draft


def test_rai_generate_profile_passes_current_profile(mock_aws) -> None:
    captured = {}

    def fake_gen_profile(prompt: str, **kwargs):
        captured["prompt"] = prompt
        captured["current_profile"] = kwargs.get("current_profile")
        return GeneratedJobProfile(
            job_title="Cloud Engineer",
            custom_description="Cloud Betrieb",
            criteria=[
                GeneratedCriterion(type="Skill", label="AWS", priority="Muss"),
                GeneratedCriterion(type="Skill", label="Kubernetes", priority="Muss"),
            ],
            job_ad_draft="Wir suchen eine:n Cloud Engineer.",
        )

    set_dependency_override(
        get_rai_service,
        lambda: {
            "generate_profile": fake_gen_profile,
            "candidate_help": lambda *a, **k: "",
            "pool_chat": lambda *a, **k: "",
        },
    )
    client = app.test_client()
    current = {
        "job_title": "Cloud Engineer",
        "custom_description": "Cloud Betrieb",
        "criteria": [{"type": "Skill", "label": "AWS", "priority": "Muss"}],
    }
    res = client.post(
        "/api/assistant/generate-profile",
        json={"prompt": "Füge Kubernetes als Muss-Skill hinzu", "current_profile": current},
    )
    assert res.status_code == 200
    assert captured["current_profile"] == current
    assert len(res.get_json()["profile"]["criteria"]) == 2


def test_refined_ui_removed_clutter_and_kept_features(mock_aws) -> None:
    client = app.test_client()
    html = client.get("/").get_data(as_text=True)

    # Removed clutter per user request
    assert 'id="compliance-btn"' not in html
    assert 'id="refresh-btn"' not in html
    assert 'id="preset-quick-chips"' not in html
    assert 'id="preset-select"' not in html
    assert "Gemini 3.8" not in html
    assert "store=False" not in html

    # Preserved & improved features
    assert 'id="toggle-filters-btn"' in html
    assert 'id="filter-drawer"' in html
    assert 'id="rai-pool-copy"' in html
    assert 'id="modal-add-docs-dropzone"' in html
    assert 'id="delete-candidate-btn"' in html
    assert 'id="bulk-delete-btn"' in html
    assert 'id="confirm-delete-modal"' in html
    assert "Ignoriert Foto, Alter, Geschlecht und Herkunft" in html


def test_patch_moves_s3_objects_when_category_changes(mock_aws) -> None:
    s3, ddb = mock_aws
    ddb.get_item.return_value = {
        "Item": {
            "candidate_id": "id-1",
            "name": "Max Muster",
            "score": Decimal("92"),
            "category": "top-kandidaten",
            "s3_key": "top-kandidaten/id-1_max.pdf",
            "documents": [{"filename": "max.pdf", "s3_key": "top-kandidaten/id-1_max.pdf"}],
        }
    }
    ddb.update_item.return_value = {
        "Attributes": {
            "candidate_id": "id-1",
            "category": "nachpruefung",
            "s3_key": "nachpruefung/id-1_max.pdf",
        }
    }

    client = app.test_client()
    # Unchanged category must NOT move S3 objects
    res_same = client.patch("/api/candidates/id-1", json={"category": "top-kandidaten"})
    assert res_same.status_code == 200
    s3.copy_object.assert_not_called()

    # Changed category MUST copy to new folder and delete old key
    res_move = client.patch("/api/candidates/id-1", json={"category": "nachpruefung"})
    assert res_move.status_code == 200
    s3.copy_object.assert_called_once()
    assert s3.copy_object.call_args.kwargs["CopySource"] == {
        "Bucket": "test-bucket",
        "Key": "top-kandidaten/id-1_max.pdf",
    }
    assert s3.copy_object.call_args.kwargs["Key"] == "nachpruefung/id-1_max.pdf"
    s3.delete_object.assert_called_once_with(Bucket="test-bucket", Key="top-kandidaten/id-1_max.pdf")
    update_vals = ddb.update_item.call_args.kwargs["ExpressionAttributeValues"]
    assert "nachpruefung/id-1_max.pdf" in update_vals.values()


def test_local_demo_bulk_move_and_delete_s3_sync(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import scripts.run_local_demo as demo

    local_root = tmp_path / ".local_demo"
    local_s3 = local_root / "s3"
    local_ddb = local_root / "dynamodb.json"
    monkeypatch.setattr(demo, "LOCAL_ROOT", local_root)
    monkeypatch.setattr(demo, "LOCAL_S3_DIR", local_s3)
    monkeypatch.setattr(demo, "LOCAL_DDB_FILE", local_ddb)

    table = demo.LocalDynamoDBTable()
    s3 = demo.LocalS3Client(ddb_table=table, trigger_lambda=False)

    s3.put_object(Bucket="test-bucket", Key="nachpruefung/cand-1/cv.pdf", Body=b"%PDF-1.4\nCV1")
    s3.put_object(Bucket="test-bucket", Key="nachpruefung/cand-1/cert.pdf", Body=b"%PDF-1.4\nCert1")
    s3.put_object(Bucket="test-bucket", Key="absage/cand-2_cv.pdf", Body=b"%PDF-1.4\nCV2")

    table.put_item(
        Item={
            "candidate_id": "cand-1",
            "name": "Lena Graf",
            "score": 74,
            "category": "nachpruefung",
            "status": "PROCESSED",
            "s3_key": "nachpruefung/cand-1/cv.pdf",
            "documents": [
                {"filename": "cv.pdf", "s3_key": "nachpruefung/cand-1/cv.pdf"},
                {"filename": "cert.pdf", "s3_key": "nachpruefung/cand-1/cert.pdf"},
            ],
        }
    )
    table.put_item(
        Item={
            "candidate_id": "cand-2",
            "name": "Jan Frei",
            "score": 40,
            "category": "absage",
            "status": "PROCESSED",
            "s3_key": "absage/cand-2_cv.pdf",
        }
    )

    set_dependency_override(get_settings, _override_settings)
    set_dependency_override(get_s3_client, lambda: s3)
    set_dependency_override(get_dynamodb_table, lambda: table)
    try:
        client = app.test_client()

        # Bulk move cand-1 -> top-kandidaten physically moves both bundle PDFs
        move_res = client.post(
            "/api/candidates/bulk-patch",
            json={"candidate_ids": ["cand-1"], "category": "top-kandidaten"},
        )
        assert move_res.status_code == 200
        moved = move_res.get_json()["updated"][0]
        assert moved["s3_key"] == "top-kandidaten/cand-1/cv.pdf"
        assert [d["s3_key"] for d in moved["documents"]] == [
            "top-kandidaten/cand-1/cv.pdf",
            "top-kandidaten/cand-1/cert.pdf",
        ]
        assert not (local_s3 / "nachpruefung" / "cand-1" / "cv.pdf").exists()
        assert (local_s3 / "top-kandidaten" / "cand-1" / "cv.pdf").is_file()
        assert (local_s3 / "top-kandidaten" / "cand-1" / "cert.pdf").is_file()

        # Single DELETE cand-1 removes both S3 files and DynamoDB entry
        del_one = client.delete("/api/candidates/cand-1")
        assert del_one.status_code == 200
        assert del_one.get_json()["status"] == "deleted"
        assert not (local_s3 / "top-kandidaten" / "cand-1" / "cv.pdf").exists()
        assert not (local_s3 / "top-kandidaten" / "cand-1" / "cert.pdf").exists()
        assert client.get("/api/candidates/cand-1").status_code == 404
        assert client.delete("/api/candidates/cand-1").status_code == 404

        # Bulk delete cand-2 + missing-id
        del_bulk = client.post(
            "/api/candidates/bulk-delete",
            json={"candidate_ids": ["cand-2", "missing-id"]},
        )
        assert del_bulk.status_code == 200
        body = del_bulk.get_json()
        assert body["deleted_count"] == 1
        assert body["deleted_ids"] == ["cand-2"]
        assert body["not_found"] == ["missing-id"]
        assert not (local_s3 / "absage" / "cand-2_cv.pdf").exists()
        assert client.get("/api/candidates/cand-2").status_code == 404

        # Empty candidate_ids rejected with 422
        assert client.post("/api/candidates/bulk-delete", json={"candidate_ids": []}).status_code == 422
    finally:
        clear_dependency_overrides()


def test_add_documents_to_existing_candidate_queues_bundle(mock_aws) -> None:
    s3, ddb = mock_aws
    uid = "id-1"
    s3.get_object.return_value = {"Body": io.BytesIO(b"%PDF-1.7\nOriginal CV")}
    ddb.update_item.return_value = {"Attributes": {"candidate_id": uid, "status": "ANALYZING"}}

    client = app.test_client()
    res = client.post(
        f"/api/candidates/{uid}/documents",
        data={
            "files": [
                (io.BytesIO(b"%PDF-1.7\nAWS Zertifikat"), "aws_zertifikat.pdf"),
                (io.BytesIO(b"%PDF-1.7\nMotivationsschreiben"), "motivation.pdf"),
            ]
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "QUEUED"
    assert body["total_documents"] == 3
    assert body["added_files"] == ["aws_zertifikat.pdf", "motivation.pdf"]
    assert body["s3_key"] == f"eingang/{uid}_bundle.json"
    assert s3.upload_fileobj.call_count == 3
    s3.put_object.assert_called_once()
    assert s3.put_object.call_args.kwargs["Key"] == f"eingang/{uid}_bundle.json"

    # Reject non-PDF upload
    bad_res = client.post(
        f"/api/candidates/{uid}/documents",
        data={"files": (io.BytesIO(b"not a pdf"), "note.txt")},
        content_type="multipart/form-data",
    )
    assert bad_res.status_code == 400

    # 404 for unknown candidate
    ddb.get_item.return_value = {}
    missing_res = client.post(
        "/api/candidates/unknown-id/documents",
        data={"files": (io.BytesIO(b"%PDF-1.7\nCert"), "cert.pdf")},
        content_type="multipart/form-data",
    )
    assert missing_res.status_code == 404


def test_upload_auto_mode_groups_multiple_people_and_bundles_same_person(mock_aws) -> None:
    s3, _ = mock_aws
    client = app.test_client()
    res = client.post(
        "/api/upload",
        data={
            "upload_mode": "auto",
            "files": [
                (
                    io.BytesIO(b"%PDF-1.7\nLEBENSLAUF - Lukas Meier\nE-Mail: lukas.meier@cloudmail.ch"),
                    "01_lukas_meier_lebenslauf.pdf",
                ),
                (
                    io.BytesIO(b"%PDF-1.7\nZERTIFIKAT\nHiermit wird best\xe4tigt, dass Lukas Meier AWS bestanden hat."),
                    "aws_zertifikat.pdf",
                ),
                (
                    io.BytesIO(b"%PDF-1.7\nLEBENSLAUF - Elena Keller\nE-Mail: elena.keller@swissdev.ch"),
                    "01_elena_keller_lebenslauf.pdf",
                ),
                (
                    io.BytesIO(b"%PDF-1.7\nLEBENSLAUF - Sandro Forrer\nE-Mail: sandro.forrer@olten-net.ch"),
                    "04_sandro_forrer_lebenslauf.pdf",
                ),
            ],
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["upload_mode"] == "auto"
    assert body["profiles_count"] == 3
    uploaded = body["uploaded"]
    assert len(uploaded) == 3
    assert uploaded[0]["documents_count"] == 2
    assert uploaded[0]["s3_key"].endswith("_bundle.json")
    assert "01_lukas_meier_lebenslauf.pdf" in uploaded[0]["filename"]
    assert "aws_zertifikat.pdf" in uploaded[0]["filename"]
    assert uploaded[1]["documents_count"] == 1
    assert uploaded[2]["documents_count"] == 1
    assert s3.upload_fileobj.call_count == 4
    s3.put_object.assert_called_once()


def test_upload_auto_mode_separates_unknown_pdfs(mock_aws) -> None:
    s3, _ = mock_aws
    client = app.test_client()
    res = client.post(
        "/api/upload",
        data={
            "upload_mode": "auto",
            "files": [
                (io.BytesIO(b"%PDF-1.7\nMinimales Dokument A"), "dok_a.pdf"),
                (io.BytesIO(b"%PDF-1.7\nMinimales Dokument B"), "dok_b.pdf"),
            ],
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["profiles_count"] == 2
    assert [u["documents_count"] for u in body["uploaded"]] == [1, 1]
    assert s3.upload_fileobj.call_count == 2
    s3.put_object.assert_not_called()

