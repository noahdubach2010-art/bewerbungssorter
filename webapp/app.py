"""Flask backend for PDF upload to S3, job profile configuration, Human-in-the-Loop review, and Rai AI assistant."""

from __future__ import annotations

import csv
import io
import json
import os
import posixpath
import re
import uuid
import zlib
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional
from urllib.parse import unquote

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from flask import Flask, Response, jsonify, render_template, request, send_file
from pydantic import BaseModel, Field, ValidationError

from assistant import (
    _sanitized_candidate_view,
    assist_on_candidate,
    chat_with_pool,
    generate_job_profile_with_rai,
)
from config import Settings, get_settings

BASE_DIR = Path(__file__).resolve().parent
PDF_MAGIC_HEADER = b"%PDF-"
EINGANG_PREFIX = "eingang/"
VALID_CATEGORIES = {"top-kandidaten", "nachpruefung", "absage", "fehler"}
VALID_HUMAN_STATUSES = {
    "KI-Vorschlag",
    "Vorauswahl",
    "Interview",
    "Angebot",
    "Eingestellt",
    "Warteliste",
    "Abgelehnt",
}
JOB_PROFILE_S3_KEY = "_config/job_profile.json"

JOB_PROFILE_PRESETS: List[Dict[str, Any]] = [
    {
        "id": "cloud-devops",
        "job_title": "Cloud / DevOps Engineer",
        "custom_description": "Aufbau und Betrieb moderner Cloud-Infrastrukturen, Infrastructure as Code, Automatisierung und CI/CD.",
        "bias_free_mode": True,
        "criteria": [
            {"type": "Skill", "label": "AWS (EC2, S3, Lambda, DynamoDB, IAM, VPC)", "priority": "Muss"},
            {"type": "Skill", "label": "Terraform / Infrastructure as Code", "priority": "Muss"},
            {"type": "Skill", "label": "Python / Scripting & APIs", "priority": "Muss"},
            {"type": "Skill", "label": "Linux, Netzwerke & Sicherheit", "priority": "Wunsch"},
            {"type": "Zertifikat", "label": "AWS Certified oder Terraform Associate", "priority": "Bonus"},
        ],
    },
    {
        "id": "kaufmaennisch-kv",
        "job_title": "Kaufmännische/r Angestellte/r (KV / Sachbearbeitung)",
        "custom_description": "Kundenbetreuung, Auftragsabwicklung, Korrespondenz, Terminkoordination sowie Unterstützung in Buchhaltung und Administration.",
        "bias_free_mode": True,
        "criteria": [
            {"type": "Zertifikat", "label": "Kaufmännische Grundbildung (KV EFZ) oder gleichwertig", "priority": "Muss"},
            {"type": "Skill", "label": "MS Office (Excel, Word, Outlook) & ERP-Systeme (z. B. SAP/Abacus)", "priority": "Muss"},
            {"type": "Sprache", "label": "Deutsch verhandlungssicher (Wort & Schrift)", "priority": "Muss"},
            {"type": "Sprache", "label": "Englisch oder Französisch (B1/B2)", "priority": "Wunsch"},
            {"type": "Präferenz", "label": "Strukturierte, zuverlässige Arbeitsweise & Teamfähigkeit", "priority": "Wunsch"},
        ],
    },
    {
        "id": "detailhandel-filialleitung",
        "job_title": "Filialleiter:in / Detailhandel",
        "custom_description": "Operative Leitung einer Verkaufsfiliale, Personalführung, Einsatzplanung, Kassenverantwortung und Kundenberatung.",
        "bias_free_mode": True,
        "criteria": [
            {"type": "Skill", "label": "Personalführung & Schicht-/Einsatzplanung", "priority": "Muss"},
            {"type": "Skill", "label": "Warenwirtschaft, Inventur & Kassenabrechnung", "priority": "Muss"},
            {"type": "Zertifikat", "label": "Detailhandelsfachfrau/-mann EFZ oder Weiterbildung Führung", "priority": "Wunsch"},
            {"type": "Präferenz", "label": "Hohe Kundenorientierung & Flexibilität bei Öffnungszeiten", "priority": "Muss"},
        ],
    },
    {
        "id": "gesundheit-pflege",
        "job_title": "Dipl. Pflegefachperson HF / FaGe",
        "custom_description": "Professionelle Pflege, Betreuung und Dokumentation von Patientinnen und Patienten im stationären oder ambulanten Umfeld.",
        "bias_free_mode": True,
        "criteria": [
            {"type": "Zertifikat", "label": "Dipl. Pflegefachperson HF/FH oder Fachperson Gesundheit EFZ", "priority": "Muss"},
            {"type": "Skill", "label": "Pflegedokumentation & Medizinaltechnik", "priority": "Muss"},
            {"type": "Präferenz", "label": "Empathie, Belastbarkeit & Bereitschaft zu Schichtdienst", "priority": "Muss"},
            {"type": "Sprache", "label": "Deutsch fliessend (Schweizerdeutsch-Verständnis)", "priority": "Wunsch"},
        ],
    },
    {
        "id": "elektro-technik",
        "job_title": "Elektroinstallateur:in / Servicetechniker:in",
        "custom_description": "Installation, Wartung und Störungsbehebung elektrischer Anlagen bei Privat- und Geschäftskunden.",
        "bias_free_mode": True,
        "criteria": [
            {"type": "Zertifikat", "label": "Elektroinstallateur:in EFZ oder Montage-Elektriker:in EFZ", "priority": "Muss"},
            {"type": "Skill", "label": "Schema lesen, Mess- & Prüftechnik (NIV)", "priority": "Muss"},
            {"type": "Zertifikat", "label": "Führerausweis Kategorie B", "priority": "Muss"},
            {"type": "Präferenz", "label": "Selbstständiges Arbeiten & freundliches Auftreten beim Kunden", "priority": "Wunsch"},
        ],
    },
    {
        "id": "marketing-kommunikation",
        "job_title": "Marketing & Kommunikation Specialist",
        "custom_description": "Planung und Umsetzung von Kampagnen, Content-Erstellung, Social Media sowie Performance-Analyse.",
        "bias_free_mode": True,
        "criteria": [
            {"type": "Skill", "label": "Content Creation, Copywriting & Social Media Management", "priority": "Muss"},
            {"type": "Skill", "label": "SEO/SEA, Google Analytics & Kampagnen-Tracking", "priority": "Wunsch"},
            {"type": "Zertifikat", "label": "Studium oder Fachausweis in Marketing / Kommunikation", "priority": "Wunsch"},
            {"type": "Präferenz", "label": "Kreativität & stilsicheres Deutsch", "priority": "Muss"},
        ],
    },
]


class ApiError(Exception):
    """Structured API error preserving HTTP status code and detail message."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class CriterionItem(BaseModel):
    type: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=200)
    priority: str = Field(default="Wunsch", pattern="^(Muss|Wunsch|Bonus)$")


class JobProfilePayload(BaseModel):
    job_title: str = Field(min_length=2, max_length=120)
    custom_description: str = Field(default="", max_length=1500)
    bias_free_mode: bool = Field(default=True)
    criteria: List[CriterionItem] = Field(default_factory=list, max_length=30)


class CandidatePatchPayload(BaseModel):
    human_status: Optional[str] = None
    category: Optional[Literal["top-kandidaten", "nachpruefung", "absage"]] = None
    score: Optional[int] = Field(default=None, ge=0, le=100)
    skills: Optional[List[str]] = Field(default=None, max_length=30)
    human_notes: Optional[str] = Field(default=None, max_length=2000)
    starred: Optional[bool] = None
    hr_rating: Optional[int] = Field(default=None, ge=0, le=5)
    scorecard: Optional[Dict[str, int]] = None
    interviewer_name: Optional[str] = Field(default=None, max_length=80)


class BulkCandidatePatchPayload(BaseModel):
    candidate_ids: List[str] = Field(min_length=1, max_length=100)
    human_status: Optional[str] = None
    category: Optional[Literal["top-kandidaten", "nachpruefung", "absage"]] = None
    starred: Optional[bool] = None


class BulkCandidateDeletePayload(BaseModel):
    candidate_ids: List[str] = Field(min_length=1, max_length=100)


class RaiGenerateProfileRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)
    current_profile: Optional[Dict[str, Any]] = None


class RaiCandidateHelpRequest(BaseModel):
    candidate_id: str = Field(min_length=1, max_length=128)
    mode: Literal["interview_questions", "invite_email", "reject_email", "custom"] = "interview_questions"
    question: str = Field(default="", max_length=1000)
    anonymize: bool = False


class RaiPoolChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    category: Optional[str] = "all"
    anonymize: bool = False


class CandidateQueryParams(BaseModel):
    category: str = "all"
    search: str = ""
    human_status: str = "all"
    sort: str = "score"
    min_score: Optional[int] = Field(default=None, ge=0, le=100)
    min_experience: Optional[float] = Field(default=None, ge=0.0)
    only_starred: bool = False
    only_unreviewed: bool = False
    only_injection_warnings: bool = False
    must_criteria_met: bool = False
    anonymize: bool = False
    ids: Optional[str] = None


app = Flask(
    __name__,
    static_folder=str(BASE_DIR / "static"),
    static_url_path="/static",
    template_folder=str(BASE_DIR / "templates"),
)
app.json.ensure_ascii = False
app.extensions["overrides"] = {}


def set_dependency_override(key: Callable[..., Any] | str, provider: Callable[..., Any]) -> None:
    """Register a dependency override (used in tests and local demo mode)."""
    overrides = app.extensions.setdefault("overrides", {})
    overrides[key] = provider


def clear_dependency_overrides() -> None:
    """Remove all registered dependency overrides."""
    app.extensions["overrides"] = {}
    app.extensions.pop("local_s3_dir_provider", None)


def _resolve_settings() -> Settings:
    overrides = app.extensions.get("overrides", {})
    if get_settings in overrides:
        return overrides[get_settings]()
    if "settings" in overrides:
        return overrides["settings"]()
    return get_settings()


def get_s3_client(settings: Settings) -> Any:
    overrides = app.extensions.get("overrides", {})
    if get_s3_client in overrides:
        return overrides[get_s3_client]()
    if "s3_client" in overrides:
        return overrides["s3_client"]()
    return boto3.client("s3", region_name=settings.aws_region)


def get_dynamodb_table(settings: Settings) -> Any:
    overrides = app.extensions.get("overrides", {})
    if get_dynamodb_table in overrides:
        return overrides[get_dynamodb_table]()
    if "dynamodb_table" in overrides:
        return overrides["dynamodb_table"]()
    resource = boto3.resource("dynamodb", region_name=settings.aws_region)
    return resource.Table(settings.dynamodb_table_name)


def get_rai_service() -> Dict[str, Any]:
    """Provide Rai AI functions (overridable in tests)."""
    overrides = app.extensions.get("overrides", {})
    if get_rai_service in overrides:
        return overrides[get_rai_service]()
    if "rai_service" in overrides:
        return overrides["rai_service"]()
    return {
        "generate_profile": generate_job_profile_with_rai,
        "candidate_help": assist_on_candidate,
        "pool_chat": chat_with_pool,
    }


@app.errorhandler(ApiError)
def handle_api_error(exc: ApiError) -> tuple[Response, int]:
    return jsonify({"detail": exc.detail}), exc.status_code


@app.errorhandler(ValidationError)
def handle_validation_error(exc: ValidationError) -> tuple[Response, int]:
    return jsonify({"detail": str(exc)}), 422


@app.after_request
def disable_static_and_html_cache(response: Response) -> Response:
    if request.path == "/" or request.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


def _parse_json_body(model_cls: type[BaseModel]) -> Any:
    raw = request.get_json(silent=True)
    if raw is None or not isinstance(raw, dict):
        raw = {}
    return model_cls.model_validate(raw)


def _parse_bool(raw: Optional[str], default: bool = False) -> bool:
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def _parse_candidate_query() -> CandidateQueryParams:
    raw_args: Dict[str, Any] = {}
    for key in (
        "category",
        "search",
        "human_status",
        "sort",
        "min_score",
        "min_experience",
        "only_starred",
        "only_unreviewed",
        "only_injection_warnings",
        "must_criteria_met",
        "anonymize",
        "ids",
    ):
        val = request.args.get(key)
        if val is not None and val != "":
            raw_args[key] = val
    return CandidateQueryParams.model_validate(raw_args)


def _resolve_gemini_config(settings: Settings) -> tuple[str, str]:
    api_key = settings.gemini_api_key or os.environ.get("GEMINI_API_KEY", "")
    model = settings.gemini_model or os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    return api_key, model


def sanitize_filename(filename: str) -> str:
    base = posixpath.basename(filename or "bewerbung.pdf").strip()
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("_")
    if not cleaned:
        cleaned = "bewerbung.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned


def _convert_decimals(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, list):
        return [_convert_decimals(v) for v in value]
    if isinstance(value, dict):
        return {k: _convert_decimals(v) for k, v in value.items()}
    return value


def _matches_search(item: Dict[str, Any], query: str) -> bool:
    needle = query.strip().lower()
    if not needle:
        return True
    haystack_parts = [
        str(item.get("name", "")),
        str(item.get("headline", "")),
        str(item.get("email", "")),
        str(item.get("location", "")),
        str(item.get("summary", "")),
        str(item.get("evaluated_role", "")),
        str(item.get("original_filename", "")),
        str(item.get("human_status", "")),
        str(item.get("human_notes", "")),
        " ".join(str(s) for s in item.get("skills", [])),
        " ".join(str(l) for l in item.get("languages", [])),
        " ".join(str(c) for c in item.get("certifications", [])),
    ]
    return needle in " ".join(haystack_parts).lower()


def _scan_all_items(table: Any) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    response = table.scan()
    items.extend(response.get("Items", []))
    while "LastEvaluatedKey" in response:
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
        items.extend(response.get("Items", []))
    return [_convert_decimals(item) for item in items]


def _default_profile() -> Dict[str, Any]:
    preset = JOB_PROFILE_PRESETS[0]
    return {
        "job_title": preset["job_title"],
        "custom_description": preset["custom_description"],
        "bias_free_mode": bool(preset.get("bias_free_mode", True)),
        "criteria": preset["criteria"],
    }


def _load_profile_from_s3(s3_client: Any, bucket: str) -> Dict[str, Any]:
    try:
        obj = s3_client.get_object(Bucket=bucket, Key=JOB_PROFILE_S3_KEY)
        raw = obj["Body"].read().decode("utf-8")
        data = json.loads(raw)
        if isinstance(data, dict) and data.get("job_title"):
            data.setdefault("bias_free_mode", True)
            return data
    except Exception:
        pass
    return _default_profile()


def _apply_dynamodb_updates(table: Any, candidate_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    expr_names: Dict[str, str] = {}
    expr_values: Dict[str, Any] = {}
    assignments: List[str] = []

    for idx, (field_name, field_value) in enumerate(updates.items()):
        name_key = f"#f{idx}"
        val_key = f":v{idx}"
        expr_names[name_key] = field_name
        expr_values[val_key] = field_value
        assignments.append(f"{name_key} = {val_key}")

    response = table.update_item(
        Key={"candidate_id": candidate_id},
        UpdateExpression="SET " + ", ".join(assignments),
        ExpressionAttributeNames=expr_names,
        ExpressionAttributeValues=expr_values,
        ReturnValues="ALL_NEW",
    )
    attrs = response.get("Attributes") if isinstance(response, dict) else None
    if isinstance(attrs, dict) and attrs:
        return _convert_decimals(attrs)
    fresh_resp = table.get_item(Key={"candidate_id": candidate_id})
    fresh = fresh_resp.get("Item", {}) if isinstance(fresh_resp, dict) else {}
    return _convert_decimals(fresh if isinstance(fresh, dict) else {})


@app.get("/")
def index() -> str:
    settings = _resolve_settings()
    return render_template(
        "index.html",
        bucket_name=settings.s3_bucket_name,
        score_top=settings.score_top_threshold,
        score_review=settings.score_review_threshold,
        max_upload_mb=settings.max_upload_mb,
    )


@app.get("/local-s3/<path:s3_key>")
def serve_local_pdf(s3_key: str) -> Response:
    local_dir_provider = app.extensions.get("local_s3_dir_provider")
    if not callable(local_dir_provider):
        raise ApiError(404, "Lokaler S3-Modus ist nicht aktiv.")
    base = Path(local_dir_provider()).resolve()
    target = (base / s3_key).resolve()
    if not target.is_relative_to(base) or not target.is_file():
        raise ApiError(404, "Lokale PDF-Datei nicht gefunden.")
    return send_file(target, mimetype="application/pdf")


@app.get("/api/health")
def health() -> Response:
    settings = _resolve_settings()
    return jsonify(
        {
            "status": "ok",
            "region": settings.aws_region,
            "bucket": settings.s3_bucket_name,
            "table": settings.dynamodb_table_name,
        }
    )


@app.get("/api/compliance")
def get_compliance() -> Response:
    settings = _resolve_settings()
    s3_client = get_s3_client(settings)
    api_key, model = _resolve_gemini_config(settings)
    profile = _load_profile_from_s3(s3_client, settings.s3_bucket_name)
    return jsonify(
        {
            "model": model,
            "rai_enabled": bool(api_key),
            "zero_data_retention": True,
            "no_model_training": True,
            "store_flag": False,
            "bias_free_mode": bool(profile.get("bias_free_mode", True)),
            "prompt_injection_shield": True,
            "human_in_the_loop": True,
            "eu_ai_act_note": (
                "KI-Scores dienen ausschliesslich als transparente Entscheidungshilfe. "
                "Die finale Auswahlentscheidung liegt jederzeit beim Recruiting-Team."
            ),
        }
    )


@app.get("/api/profile/presets")
def get_profile_presets() -> Response:
    return jsonify({"presets": JOB_PROFILE_PRESETS})


@app.get("/api/profile")
def get_active_profile() -> Response:
    settings = _resolve_settings()
    s3_client = get_s3_client(settings)
    return jsonify(_load_profile_from_s3(s3_client, settings.s3_bucket_name))


@app.put("/api/profile")
def update_active_profile() -> Response:
    settings = _resolve_settings()
    s3_client = get_s3_client(settings)
    payload: JobProfilePayload = _parse_json_body(JobProfilePayload)
    data = payload.model_dump()
    s3_client.put_object(
        Bucket=settings.s3_bucket_name,
        Key=JOB_PROFILE_S3_KEY,
        Body=json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
    return jsonify({"status": "saved", "profile": data})


def _validate_uploaded_pdfs(files: List[Any], max_upload_mb: int) -> List[tuple[str, bytes]]:
    if not files:
        raise ApiError(400, "Keine Dateien übermittelt.")

    max_bytes = max_upload_mb * 1024 * 1024
    validated_files: List[tuple[str, bytes]] = []

    for upload in files:
        original_name = upload.filename or "bewerbung.pdf"
        if not original_name.lower().endswith(".pdf"):
            raise ApiError(
                400,
                f"Ungültiges Format bei '{original_name}': Nur PDF-Dateien sind erlaubt.",
            )

        content = upload.read()
        if not content:
            raise ApiError(400, f"Die Datei '{original_name}' ist leer.")
        if len(content) > max_bytes:
            raise ApiError(
                413,
                f"'{original_name}' überschreitet das Limit von {max_upload_mb} MB.",
            )
        if not content.lstrip().startswith(PDF_MAGIC_HEADER):
            raise ApiError(
                400,
                f"'{original_name}' enthält keinen gültigen PDF-Header (%PDF-).",
            )
        validated_files.append((sanitize_filename(original_name), content))

    return validated_files


_GROUPING_STOPWORDS = {
    "lebenslauf",
    "curriculum",
    "vitae",
    "cv",
    "zertifikat",
    "zertifikate",
    "certificate",
    "cert",
    "diplom",
    "diplomierte",
    "diplomierter",
    "motivationsschreiben",
    "anschreiben",
    "motivation",
    "zeugnis",
    "arbeitszeugnis",
    "kurzprofil",
    "bewerbung",
    "bewerbungsunterlagen",
    "unterlagen",
    "dossier",
    "bescheinigung",
    "qualifikation",
    "pruefungsdokument",
    "dokument",
    "dokumente",
    "minimales",
    "allgemeine",
    "persoenliche",
    "daten",
    "beruflicher",
    "werdegang",
    "ausbildung",
    "abschluesse",
    "fachkompetenzen",
    "kompetenzen",
    "kenntnisse",
    "faehigkeiten",
    "sprachen",
    "referenzen",
    "seite",
    "vertraulich",
    "telefon",
    "tel",
    "mail",
    "email",
    "adresse",
    "wohnort",
    "beilage",
    "beilagen",
    "betreff",
    "datum",
    "als",
    "fuer",
    "mit",
    "bei",
    "und",
    "von",
    "zur",
    "zum",
    "der",
    "die",
    "das",
    "ein",
    "eine",
    "amazon",
    "web",
    "services",
    "training",
    "certification",
    "python",
    "institute",
    "openedg",
    "switzerland",
    "sap",
    "global",
    "bildungszentrum",
    "gesundheit",
    "soziales",
    "kanton",
    "solothurn",
    "schweiz",
    "zuerich",
    "bern",
    "basel",
    "olten",
    "grenchen",
    "biel",
    "langenthal",
    "ag",
    "gmbh",
    "sehr",
    "geehrte",
    "damen",
    "herren",
    "freundliche",
    "gruesse",
    "senior",
    "junior",
    "cloud",
    "devops",
    "engineer",
    "developer",
    "dipl",
    "pflegefachfrau",
    "pflegefachmann",
    "pflegefachperson",
    "fachmann",
    "fachfrau",
    "kaufmaennischer",
    "kaufmaennische",
    "sachbearbeiter",
    "sachbearbeiterin",
    "empfangsmitarbeiterin",
    "empfang",
    "koch",
    "security",
    "analyst",
    "aws",
    "hf",
    "fage",
    "efz",
    "kv",
    "top",
    "kandidat",
    "kandidatin",
    "nachpruefung",
    "absage",
    "unvollstaendig",
    "prompt",
    "injection",
    "leerer",
    "info",
    "noreply",
    "no",
    "reply",
    "hr",
    "personalabteilung",
}

_PDF_STREAM_RE = re.compile(rb"stream\r?\n(.*?)\r?\n?endstream", re.DOTALL)
_PDF_TEXT_LITERAL_RE = re.compile(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)")
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")


def _normalize_person_token(text: str) -> str:
    """Normalize text for accent-insensitive person matching."""
    lowered = text.lower()
    for src, dst in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        lowered = lowered.replace(src, dst)
    return re.sub(r"\s+", " ", lowered).strip()


def _extract_pdf_text_for_grouping(pdf_bytes: bytes) -> str:
    """Extract readable text from first 3 PDF pages with a pure-Python fallback."""
    parts: List[str] = []
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages[:3]:
            extracted = page.extract_text() or ""
            if extracted.strip():
                parts.append(extracted)
    except Exception:
        pass

    chunks: List[bytes] = [pdf_bytes]
    for match in _PDF_STREAM_RE.finditer(pdf_bytes):
        raw_stream = match.group(1)
        for candidate in (raw_stream, raw_stream.strip(b"\r\n")):
            for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
                try:
                    chunks.append(zlib.decompress(candidate, wbits))
                    break
                except Exception:
                    continue

    fallback_lines: List[str] = []
    for chunk in chunks:
        latin = chunk.decode("latin-1", errors="ignore")
        literals = [
            m.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
            for m in _PDF_TEXT_LITERAL_RE.findall(latin)
        ]
        if literals:
            fallback_lines.extend(literals)
        elif not parts:
            fallback_lines.append(latin)

    combined = "\n".join(parts + fallback_lines)
    return re.sub(r"\s+", " ", combined).strip()


def _is_plausible_person_name(norm_name: str) -> bool:
    words = [w for w in re.split(r"[\s-]+", norm_name) if w]
    if not (2 <= len(words) <= 3):
        return False
    if any(len(w) < 2 or not w.isalpha() for w in words):
        return False
    if any(w in _GROUPING_STOPWORDS for w in words):
        return False
    return True


def _extract_person_identity(safe_name: str, pdf_text: str) -> Dict[str, Any]:
    """Extract emails, likely full names, and normalized text for multi-person upload grouping."""
    emails = {m.lower() for m in _EMAIL_RE.findall(pdf_text)}
    text_names: set[str] = set()
    primary_name: Optional[str] = None

    def _add_name(raw: str, set_primary: bool = False) -> None:
        nonlocal primary_name
        norm = _normalize_person_token(re.sub(r"[^A-Za-zÄÖÜäöüßÉÈÀéèà\s-]", " ", raw))
        if _is_plausible_person_name(norm):
            text_names.add(norm)
            if set_primary and primary_name is None:
                primary_name = norm

    patterns = (
        r"(?:LEBENSLAUF|Lebenslauf|CURRICULUM\s+VITAE)\s*[-–:|]\s*([A-ZÄÖÜ][A-Za-zÄÖÜäöüßÉÈÀéèà-]+(?:\s+[A-ZÄÖÜ][A-Za-zÄÖÜäöüßÉÈÀéèà-]+){1,2})",
        r"Hiermit\s+wird\s+best[äa]tigt,\s*dass\s+([A-ZÄÖÜ][a-zäöüßéèà-]+\s+[A-ZÄÖÜ][a-zäöüßéèà-]+(?:\s+[A-ZÄÖÜ][a-zäöüßéèà-]+)?)",
        r"(?:Freundliche\s+Gr[üu](?:sse|ße)|Mit\s+freundlichen\s+Gr[üu](?:ssen|ßen))\s+([A-ZÄÖÜ][a-zäöüßéèà-]+\s+[A-ZÄÖÜ][a-zäöüßéèà-]+)",
        r"(?:Name|Bewerber(?:in)?|Kandidat(?:in)?)\s*:\s*([A-ZÄÖÜ][A-Za-zÄÖÜäöüßÉÈÀéèà-]+\s+[A-ZÄÖÜ][A-Za-zÄÖÜäöüßÉÈÀéèà-]+)",
    )
    for pat in patterns:
        for match in re.findall(pat, pdf_text):
            _add_name(match, set_primary=True)

    # Header block check in the first ~300 characters (Title Case or ALL-CAPS)
    header_slice = pdf_text[:320]
    for pat in (
        r"\b([A-ZÄÖÜ]{2,}\s+[A-ZÄÖÜ]{2,})\b",
        r"\b([A-ZÄÖÜ][a-zäöüßéèà]{1,20}\s+[A-ZÄÖÜ][a-zäöüßéèà]{1,20})\b",
    ):
        for match in re.findall(pat, header_slice):
            _add_name(match, set_primary=True)

    for email in sorted(emails):
        local = email.split("@", 1)[0]
        parts = [p for p in re.split(r"[._-]+", local) if p]
        if len(parts) == 2 and all(p.isalpha() and len(p) >= 2 for p in parts):
            _add_name(" ".join(parts), set_primary=False)

    stem = safe_name[:-4] if safe_name.lower().endswith(".pdf") else safe_name
    tokens = [
        _normalize_person_token(tok)
        for tok in re.split(r"[_\-\s.]+", stem)
        if tok and not tok.isdigit()
    ]
    name_tokens = [t for t in tokens if t.isalpha() and len(t) >= 2 and t not in _GROUPING_STOPWORDS]
    filename_name: Optional[str] = None
    if 2 <= len(name_tokens) <= 3:
        candidate_fn = " ".join(name_tokens)
        if _is_plausible_person_name(candidate_fn):
            filename_name = candidate_fn
            if primary_name is None:
                primary_name = candidate_fn

    all_names = set(text_names)
    if filename_name:
        all_names.add(filename_name)

    return {
        "emails": emails,
        "names": all_names,
        "primary_name": primary_name,
        "norm_text": _normalize_person_token(pdf_text),
    }


def _group_uploaded_pdfs_by_person(
    validated_files: List[tuple[str, bytes]],
) -> List[List[tuple[str, bytes]]]:
    """Group multi-file uploads by detected applicant identity while separating distinct people."""
    n = len(validated_files)
    if n <= 1:
        return [validated_files]

    identities = [
        _extract_person_identity(safe_name, _extract_pdf_text_for_grouping(content))
        for safe_name, content in validated_files
    ]

    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    for i in range(n):
        for j in range(i + 1, n):
            id_i, id_j = identities[i], identities[j]
            # Explicit conflict guard: different emails or different primary names without shared identity
            if id_i["emails"] and id_j["emails"] and id_i["emails"].isdisjoint(id_j["emails"]):
                continue
            p_i, p_j = id_i["primary_name"], id_j["primary_name"]
            if p_i and p_j and p_i != p_j and p_i not in id_j["names"] and p_j not in id_i["names"]:
                continue

            same_email = bool(id_i["emails"] & id_j["emails"])
            same_name = bool(id_i["names"] & id_j["names"])
            cross_text_match = False
            if not (same_email or same_name):
                for name in id_i["names"]:
                    if re.search(rf"\b{re.escape(name)}\b", id_j["norm_text"]):
                        cross_text_match = True
                        break
                if not cross_text_match:
                    for name in id_j["names"]:
                        if re.search(rf"\b{re.escape(name)}\b", id_i["norm_text"]):
                            cross_text_match = True
                            break

            if same_email or same_name or cross_text_match:
                union(i, j)

    grouped: Dict[int, List[tuple[str, bytes]]] = {}
    for idx, item in enumerate(validated_files):
        root = find(idx)
        grouped.setdefault(root, []).append(item)

    return list(grouped.values())


@app.post("/api/upload")
def upload_pdfs() -> Response:
    settings = _resolve_settings()
    s3_client = get_s3_client(settings)
    files = [f for f in request.files.getlist("files") if f and (f.filename or f.stream)]
    validated_files = _validate_uploaded_pdfs(files, settings.max_upload_mb)

    upload_mode = (request.form.get("upload_mode") or "").strip().lower()
    if upload_mode not in {"auto", "bundle", "single"}:
        bundle = _parse_bool(request.form.get("bundle"), default=True)
        upload_mode = "bundle" if bundle else "single"

    if upload_mode == "bundle":
        groups = [validated_files]
    elif upload_mode == "single":
        groups = [[item] for item in validated_files]
    else:
        groups = _group_uploaded_pdfs_by_person(validated_files)

    uploaded = []
    for group in groups:
        candidate_id = str(uuid.uuid4())
        if len(group) > 1:
            doc_keys: List[str] = []
            filenames: List[str] = []
            used_names: set[str] = set()

            for idx, (safe_name, content) in enumerate(group, start=1):
                unique_name = safe_name if safe_name not in used_names else f"{idx}_{safe_name}"
                used_names.add(unique_name)
                doc_key = f"documents/{candidate_id}/{unique_name}"
                s3_client.upload_fileobj(
                    io.BytesIO(content),
                    settings.s3_bucket_name,
                    doc_key,
                    ExtraArgs={"ContentType": "application/pdf"},
                )
                doc_keys.append(doc_key)
                filenames.append(unique_name)

            manifest_key = f"{EINGANG_PREFIX}{candidate_id}_bundle.json"
            manifest_body = json.dumps(
                {"candidate_id": candidate_id, "documents": doc_keys},
                ensure_ascii=False,
            ).encode("utf-8")
            s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=manifest_key,
                Body=manifest_body,
                ContentType="application/json",
            )
            uploaded.append(
                {
                    "candidate_id": candidate_id,
                    "filename": ", ".join(filenames),
                    "documents_count": len(filenames),
                    "s3_key": manifest_key,
                    "status": "UPLOADED",
                }
            )
        else:
            safe_name, content = group[0]
            s3_key = f"{EINGANG_PREFIX}{candidate_id}_{safe_name}"
            s3_client.upload_fileobj(
                io.BytesIO(content),
                settings.s3_bucket_name,
                s3_key,
                ExtraArgs={"ContentType": "application/pdf"},
            )
            uploaded.append(
                {
                    "candidate_id": candidate_id,
                    "filename": safe_name,
                    "documents_count": 1,
                    "s3_key": s3_key,
                    "status": "UPLOADED",
                }
            )

    return jsonify(
        {
            "uploaded": uploaded,
            "upload_mode": upload_mode,
            "profiles_count": len(uploaded),
        }
    )


def _must_criteria_satisfied(item: Dict[str, Any]) -> bool:
    matches = item.get("criteria_matches") or []
    must_items = [
        m
        for m in matches
        if isinstance(m, dict) and str(m.get("priority", "")).strip().lower() == "muss"
    ]
    if not must_items:
        return False
    return all(str(m.get("status", "")).strip().lower() == "erfüllt" for m in must_items)


def _filter_and_sort_candidates(
    items: List[Dict[str, Any]],
    *,
    search: str = "",
    human_status: str = "all",
    sort: str = "score",
    min_score: Optional[int] = None,
    min_experience: Optional[float] = None,
    only_starred: bool = False,
    only_unreviewed: bool = False,
    only_injection_warnings: bool = False,
    must_criteria_met: bool = False,
) -> List[Dict[str, Any]]:
    if sort == "experience":
        items.sort(
            key=lambda x: (float(x.get("experience_years", 0) or 0), int(x.get("score") or 0)),
            reverse=True,
        )
    elif sort == "date":
        items.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
    elif sort == "name":
        items.sort(key=lambda x: str(x.get("name") or "").lower())
    elif sort == "rating":
        items.sort(
            key=lambda x: (int(x.get("hr_rating") or 0), int(x.get("score") or 0)),
            reverse=True,
        )
    else:
        items.sort(key=lambda x: (int(x.get("score") or 0), str(x.get("created_at") or "")), reverse=True)

    filtered: List[Dict[str, Any]] = []
    for item in items:
        if not _matches_search(item, search):
            continue
        if human_status and human_status != "all":
            if (item.get("human_status") or "KI-Vorschlag") != human_status:
                continue
        if min_score is not None and int(item.get("score", 0) or 0) < min_score:
            continue
        if min_experience is not None and float(item.get("experience_years", 0) or 0) < min_experience:
            continue
        if only_starred and not bool(item.get("starred", False)):
            continue
        if only_unreviewed and (
            bool(item.get("human_reviewed", False))
            or (item.get("human_status") or "KI-Vorschlag") != "KI-Vorschlag"
        ):
            continue
        if only_injection_warnings and not bool(item.get("prompt_injection_detected", False)):
            continue
        if must_criteria_met and not _must_criteria_satisfied(item):
            continue
        filtered.append(item)
    return filtered


def _sanitize_csv_cell(value: Any) -> str:
    text = str(value if value is not None else "")
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def _prepend_activity_log(
    existing: Dict[str, Any],
    entries: List[str],
    actor: Optional[str] = None,
) -> List[Dict[str, str]]:
    prev = existing.get("activity_log")
    history: List[Dict[str, str]] = [
        dict(item) for item in prev if isinstance(item, dict)
    ] if isinstance(prev, list) else []
    now_iso = datetime.now(timezone.utc).isoformat()
    actor_name = (actor or "").strip() or "Recruiting-Team"
    new_items = [
        {"timestamp": now_iso, "actor": actor_name, "action": entry}
        for entry in entries
        if entry
    ]
    return (new_items + history)[:25]


def _load_filtered_candidates(table: Any, params: CandidateQueryParams) -> List[Dict[str, Any]]:
    if params.category and params.category != "all":
        if params.category not in VALID_CATEGORIES:
            raise ApiError(400, f"Unbekannte Kategorie: {params.category}")
        response = table.query(
            IndexName="category-score-index",
            KeyConditionExpression=Key("category").eq(params.category),
            ScanIndexForward=False,
        )
        items = [_convert_decimals(item) for item in response.get("Items", [])]
    else:
        items = _scan_all_items(table)

    return _filter_and_sort_candidates(
        items,
        search=params.search,
        human_status=params.human_status,
        sort=params.sort,
        min_score=params.min_score,
        min_experience=params.min_experience,
        only_starred=params.only_starred,
        only_unreviewed=params.only_unreviewed,
        only_injection_warnings=params.only_injection_warnings,
        must_criteria_met=params.must_criteria_met,
    )


@app.get("/api/candidates")
def list_candidates() -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    params = _parse_candidate_query()
    filtered = _load_filtered_candidates(table, params)
    return jsonify({"count": len(filtered), "candidates": filtered})


@app.get("/api/candidates/export")
def export_candidates_csv() -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    params = _parse_candidate_query()
    filtered = _load_filtered_candidates(table, params)

    if params.ids:
        id_set = {part.strip() for part in params.ids.split(",") if part.strip()}
        filtered = [c for c in filtered if c.get("candidate_id") in id_set]

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output, delimiter=",", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(
        [
            "Kandidat-ID",
            "Name",
            "E-Mail",
            "Ort",
            "Score",
            "KI-Score",
            "Ordner",
            "Recruiting-Status",
            "HR-Bewertung (1-5)",
            "Favorit",
            "Erfahrung (Jahre)",
            "Zielposition",
            "Top-Skills",
            "Sicherheitswarnung",
            "Zusammenfassung",
            "Interne Notizen",
        ]
    )

    for idx, item in enumerate(filtered, start=1):
        view = (
            _sanitized_candidate_view(item, anonymize=True, alias=f"Kandidat #{idx}")
            if params.anonymize
            else item
        )
        email_val = "[Anonymisiert]" if params.anonymize else item.get("email", "")
        writer.writerow(
            [
                _sanitize_csv_cell(item.get("candidate_id", "")),
                _sanitize_csv_cell(view.get("name", "")),
                _sanitize_csv_cell(email_val),
                _sanitize_csv_cell(view.get("location", "")),
                item.get("score", 0),
                item.get("ai_score", item.get("score", 0)),
                _sanitize_csv_cell(item.get("category", "")),
                _sanitize_csv_cell(item.get("human_status") or "KI-Vorschlag"),
                item.get("hr_rating", 0) or "",
                "Ja" if item.get("starred") else "Nein",
                item.get("experience_years", 0),
                _sanitize_csv_cell(item.get("evaluated_role", "")),
                _sanitize_csv_cell(", ".join(str(s) for s in (item.get("skills") or []))),
                "Ja" if item.get("prompt_injection_detected") else "Nein",
                _sanitize_csv_cell(view.get("summary", "")),
                _sanitize_csv_cell(view.get("human_notes", "")),
            ]
        )

    filename = "kandidaten-anonymisiert.csv" if params.anonymize else "kandidaten-export.csv"
    return Response(
        output.getvalue().encode("utf-8"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _strip_uuid_prefix(filename: str) -> str:
    return re.sub(
        r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}_",
        "",
        filename,
    )


def _is_missing_s3_error(exc: Exception) -> bool:
    if isinstance(exc, FileNotFoundError):
        return True
    if isinstance(exc, ClientError):
        code = str(exc.response.get("Error", {}).get("Code", ""))
        return code in {"NoSuchKey", "404", "NotFound"}
    return False


def _normalize_candidate_docs(existing: Dict[str, Any]) -> List[Dict[str, str]]:
    docs: List[Dict[str, str]] = []
    for doc in existing.get("documents") or []:
        if not isinstance(doc, dict):
            continue
        doc_key = unquote(str(doc.get("s3_key") or "").lstrip("/"))
        if not doc_key:
            continue
        raw_name = str(doc.get("filename") or _strip_uuid_prefix(posixpath.basename(doc_key)))
        docs.append({"filename": sanitize_filename(_strip_uuid_prefix(raw_name)), "s3_key": doc_key})

    if not docs and existing.get("s3_key"):
        primary_key = unquote(str(existing["s3_key"]).lstrip("/"))
        raw_name = str(existing.get("original_filename") or "").strip()
        if not raw_name or "," in raw_name:
            raw_name = _strip_uuid_prefix(posixpath.basename(primary_key))
        docs.append({"filename": sanitize_filename(_strip_uuid_prefix(raw_name)), "s3_key": primary_key})
    return docs


def _collect_candidate_s3_keys(existing: Dict[str, Any]) -> List[str]:
    keys: List[str] = []
    seen: set[str] = set()
    candidates_keys = [existing.get("s3_key")]
    for doc in existing.get("documents") or []:
        if isinstance(doc, dict):
            candidates_keys.append(doc.get("s3_key"))
    for raw_key in candidates_keys:
        if not isinstance(raw_key, str):
            continue
        clean = unquote(raw_key.strip().lstrip("/"))
        if clean and clean not in seen:
            seen.add(clean)
            keys.append(clean)
    return keys


def _target_s3_key_for_category(
    old_key: str,
    candidate_id: str,
    filename: str,
    target_category: str,
) -> str:
    clean_old = old_key.lstrip("/")
    for cat in VALID_CATEGORIES:
        prefix = f"{cat}/"
        if clean_old.startswith(prefix):
            suffix = clean_old[len(prefix):]
            return f"{target_category}/{suffix}"
    return f"{target_category}/{candidate_id}_{sanitize_filename(filename)}"


def _move_candidate_s3_objects(
    s3_client: Any,
    bucket: str,
    existing: Dict[str, Any],
    target_category: str,
) -> tuple[Optional[str], List[Dict[str, str]], int]:
    docs = _normalize_candidate_docs(existing)
    if not docs:
        return None, [], 0

    candidate_id = str(existing.get("candidate_id") or "")
    updated_docs: List[Dict[str, str]] = []
    moved_count = 0

    for doc in docs:
        old_key = doc["s3_key"]
        fname = doc["filename"]
        if old_key.startswith(f"{target_category}/"):
            updated_docs.append({"filename": fname, "s3_key": old_key})
            continue

        new_key = _target_s3_key_for_category(old_key, candidate_id, fname, target_category)
        if new_key == old_key:
            updated_docs.append({"filename": fname, "s3_key": old_key})
            continue

        try:
            s3_client.copy_object(
                Bucket=bucket,
                CopySource={"Bucket": bucket, "Key": old_key},
                Key=new_key,
                ContentType="application/pdf",
                MetadataDirective="REPLACE",
            )
            s3_client.delete_object(Bucket=bucket, Key=old_key)
            moved_count += 1
            updated_docs.append({"filename": fname, "s3_key": new_key})
        except Exception as exc:
            if _is_missing_s3_error(exc):
                updated_docs.append({"filename": fname, "s3_key": old_key})
            else:
                raise ApiError(502, f"S3-Verschiebung fehlgeschlagen: {exc}") from exc

    primary_key = updated_docs[0]["s3_key"] if updated_docs else None
    return primary_key, updated_docs, moved_count


def _delete_candidate_with_s3(
    s3_client: Any,
    table: Any,
    bucket: str,
    candidate_id: str,
) -> Optional[List[str]]:
    existing = table.get_item(Key={"candidate_id": candidate_id}).get("Item")
    if not existing:
        return None

    deleted_keys: List[str] = []
    for s3_key in _collect_candidate_s3_keys(existing):
        try:
            s3_client.delete_object(Bucket=bucket, Key=s3_key)
            deleted_keys.append(s3_key)
        except Exception as exc:
            if not _is_missing_s3_error(exc):
                raise ApiError(502, f"S3-Löschung fehlgeschlagen: {exc}") from exc

    table.delete_item(Key={"candidate_id": candidate_id})
    return deleted_keys


@app.post("/api/candidates/bulk-patch")
def bulk_update_candidates() -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    payload: BulkCandidatePatchPayload = _parse_json_body(BulkCandidatePatchPayload)

    if (
        payload.human_status is None
        and payload.category is None
        and payload.starred is None
    ):
        raise ApiError(
            400,
            "Mindestens ein Feld (human_status, category oder starred) muss angegeben werden.",
        )

    if payload.human_status is not None and payload.human_status not in VALID_HUMAN_STATUSES:
        raise ApiError(400, f"Ungültiger Status '{payload.human_status}'.")

    unique_ids = list(dict.fromkeys(cid.strip() for cid in payload.candidate_ids if cid.strip()))
    if not unique_ids:
        raise ApiError(400, "Keine gültigen Kandidaten-IDs übermittelt.")

    updated_items: List[Dict[str, Any]] = []
    not_found: List[str] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    for cid in unique_ids:
        existing = table.get_item(Key={"candidate_id": cid}).get("Item")
        if not existing:
            not_found.append(cid)
            continue

        updates: Dict[str, Any] = {}
        log_entries: List[str] = []
        if payload.human_status is not None:
            updates["human_status"] = payload.human_status
            updates["human_reviewed"] = True
            log_entries.append(f"Sammel-Aktion · Status auf '{payload.human_status}' gesetzt")
        if payload.category is not None:
            prev_cat = existing.get("category") or ""
            updates["category"] = payload.category
            updates["human_reviewed"] = True
            if prev_cat != payload.category:
                primary_key, moved_docs, moved_count = _move_candidate_s3_objects(
                    s3_client,
                    settings.s3_bucket_name,
                    existing,
                    payload.category,
                )
                if moved_count > 0 and primary_key:
                    updates["s3_key"] = primary_key
                    updates["documents"] = moved_docs
                log_entries.append(f"Sammel-Aktion · Ordner auf '{payload.category}' geändert")
        if payload.starred is not None:
            updates["starred"] = bool(payload.starred)
            log_entries.append(
                "Sammel-Aktion · Als Favorit markiert"
                if payload.starred
                else "Sammel-Aktion · Favorit entfernt"
            )

        updates["activity_log"] = _prepend_activity_log(existing, log_entries)
        updates["updated_at"] = now_iso
        updated_items.append(_apply_dynamodb_updates(table, cid, updates))

    return jsonify(
        {
            "status": "updated",
            "updated_count": len(updated_items),
            "updated": updated_items,
            "not_found": not_found,
        }
    )


@app.post("/api/candidates/bulk-delete")
def bulk_delete_candidates() -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    payload: BulkCandidateDeletePayload = _parse_json_body(BulkCandidateDeletePayload)

    unique_ids = list(dict.fromkeys(cid.strip() for cid in payload.candidate_ids if cid.strip()))
    if not unique_ids:
        raise ApiError(400, "Keine gültigen Kandidaten-IDs übermittelt.")

    deleted_ids: List[str] = []
    not_found: List[str] = []
    for cid in unique_ids:
        deleted_keys = _delete_candidate_with_s3(
            s3_client,
            table,
            settings.s3_bucket_name,
            cid,
        )
        if deleted_keys is None:
            not_found.append(cid)
        else:
            deleted_ids.append(cid)

    return jsonify(
        {
            "status": "deleted",
            "deleted_count": len(deleted_ids),
            "deleted_ids": deleted_ids,
            "not_found": not_found,
        }
    )


@app.get("/api/candidates/<candidate_id>")
def get_candidate(candidate_id: str) -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    response = table.get_item(Key={"candidate_id": candidate_id})
    item = response.get("Item")
    if not item:
        raise ApiError(404, "Kandidat nicht gefunden.")
    return jsonify(_convert_decimals(item))


@app.delete("/api/candidates/<candidate_id>")
def delete_candidate(candidate_id: str) -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    deleted_keys = _delete_candidate_with_s3(
        s3_client,
        table,
        settings.s3_bucket_name,
        candidate_id,
    )
    if deleted_keys is None:
        raise ApiError(404, "Kandidat nicht gefunden.")
    return jsonify(
        {
            "status": "deleted",
            "candidate_id": candidate_id,
            "deleted_s3_keys": deleted_keys,
        }
    )


@app.patch("/api/candidates/<candidate_id>")
def update_candidate_human_review(candidate_id: str) -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    payload: CandidatePatchPayload = _parse_json_body(CandidatePatchPayload)

    response = table.get_item(Key={"candidate_id": candidate_id})
    existing = response.get("Item")
    if not existing:
        raise ApiError(404, "Kandidat nicht gefunden.")

    updates: Dict[str, Any] = {}
    log_entries: List[str] = []
    mark_reviewed = False

    if payload.human_status is not None:
        if payload.human_status not in VALID_HUMAN_STATUSES:
            raise ApiError(400, f"Ungültiger Status '{payload.human_status}'.")
        prev_status = existing.get("human_status") or "KI-Vorschlag"
        updates["human_status"] = payload.human_status
        mark_reviewed = True
        if prev_status != payload.human_status:
            log_entries.append(f"Status: {prev_status} → {payload.human_status}")
    if payload.category is not None:
        prev_cat = existing.get("category") or ""
        updates["category"] = payload.category
        mark_reviewed = True
        if prev_cat != payload.category:
            primary_key, moved_docs, moved_count = _move_candidate_s3_objects(
                s3_client,
                settings.s3_bucket_name,
                existing,
                payload.category,
            )
            if moved_count > 0 and primary_key:
                updates["s3_key"] = primary_key
                updates["documents"] = moved_docs
            log_entries.append(f"Ordner geändert zu '{payload.category}'")
    if payload.score is not None:
        updates["score"] = int(payload.score)
        prev_score = int(existing.get("score") if existing.get("score") is not None else payload.score)
        if "ai_score" not in existing:
            updates["ai_score"] = prev_score
        mark_reviewed = True
        if prev_score != int(payload.score):
            log_entries.append(f"Manueller Score auf {int(payload.score)}/100 angepasst")
    if payload.skills is not None:
        deduped_skills: List[str] = []
        seen_skills: set[str] = set()
        for raw_skill in payload.skills:
            if not isinstance(raw_skill, str):
                continue
            cleaned = raw_skill.strip()
            if cleaned and cleaned.lower() not in seen_skills:
                seen_skills.add(cleaned.lower())
                deduped_skills.append(cleaned)
        updates["skills"] = deduped_skills[:30]
        mark_reviewed = True
        if updates["skills"] != list(existing.get("skills") or []):
            log_entries.append(f"Skill-Tags aktualisiert ({len(updates['skills'])} Tags)")
    if payload.human_notes is not None:
        cleaned_notes = payload.human_notes.strip()
        updates["human_notes"] = cleaned_notes
        mark_reviewed = True
        if cleaned_notes != str(existing.get("human_notes") or "").strip():
            log_entries.append("Interne Recruiter-Notizen gespeichert")
    if payload.starred is not None:
        prev_starred = bool(existing.get("starred", False))
        next_starred = bool(payload.starred)
        updates["starred"] = next_starred
        if prev_starred != next_starred:
            log_entries.append("Als Favorit markiert" if next_starred else "Aus Favoriten entfernt")
    if payload.hr_rating is not None:
        prev_rating = int(existing.get("hr_rating") or 0)
        next_rating = int(payload.hr_rating)
        updates["hr_rating"] = next_rating
        mark_reviewed = True
        if prev_rating != next_rating:
            log_entries.append(f"HR-Sternebewertung: {next_rating}/5")
    if payload.scorecard is not None:
        if len(payload.scorecard) > 10:
            raise ApiError(400, "Maximal 10 Scorecard-Dimensionen erlaubt.")
        clean_scorecard: Dict[str, int] = {}
        for k, v in payload.scorecard.items():
            key_clean = str(k).strip()[:50]
            if not key_clean:
                continue
            val_int = int(v)
            if val_int < 0 or val_int > 5:
                raise ApiError(400, "Scorecard-Werte müssen zwischen 0 und 5 liegen.")
            clean_scorecard[key_clean] = val_int
        prev_scorecard = {
            str(k): int(v)
            for k, v in (existing.get("scorecard") or {}).items()
            if isinstance(existing.get("scorecard"), dict)
        }
        updates["scorecard"] = clean_scorecard
        mark_reviewed = True
        if prev_scorecard != clean_scorecard:
            log_entries.append("Interview-Scorecard aktualisiert")

    if not updates:
        return jsonify({"status": "unchanged", "candidate": _convert_decimals(existing)})

    if mark_reviewed:
        updates["human_reviewed"] = True
    if log_entries:
        updates["activity_log"] = _prepend_activity_log(
            existing,
            log_entries,
            actor=payload.interviewer_name,
        )
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    updated = _apply_dynamodb_updates(table, candidate_id, updates)
    return jsonify({"status": "updated", "candidate": updated})


@app.post("/api/candidates/<candidate_id>/documents")
def add_candidate_documents(candidate_id: str) -> Response:
    """Attach additional PDFs (CV, certificates, cover letter) to an existing candidate and trigger re-evaluation."""
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)

    existing = table.get_item(Key={"candidate_id": candidate_id}).get("Item")
    if not existing:
        raise ApiError(404, "Kandidat nicht gefunden.")

    files = [f for f in request.files.getlist("files") if f and (f.filename or f.stream)]
    newly_validated = _validate_uploaded_pdfs(files, settings.max_upload_mb)

    existing_loaded: List[tuple[str, bytes]] = []
    for doc in _normalize_candidate_docs(existing):
        try:
            obj = s3_client.get_object(Bucket=settings.s3_bucket_name, Key=doc["s3_key"])
            pdf_bytes = obj["Body"].read()
            if pdf_bytes:
                existing_loaded.append((doc["filename"], pdf_bytes))
        except Exception as exc:
            if not _is_missing_s3_error(exc):
                raise ApiError(502, f"Bestehendes Dokument konnte nicht geladen werden: {exc}") from exc

    doc_keys: List[str] = []
    used_names: set[str] = set()
    added_names: List[str] = []
    combined = [(fname, content, False) for fname, content in existing_loaded] + [
        (fname, content, True) for fname, content in newly_validated
    ]

    for idx, (fname, pdf_bytes, is_new) in enumerate(combined, start=1):
        unique_name = fname if fname not in used_names else f"{idx}_{fname}"
        used_names.add(unique_name)
        doc_key = f"documents/{candidate_id}/{unique_name}"
        s3_client.upload_fileobj(
            io.BytesIO(pdf_bytes),
            settings.s3_bucket_name,
            doc_key,
            ExtraArgs={"ContentType": "application/pdf"},
        )
        doc_keys.append(doc_key)
        if is_new:
            added_names.append(unique_name)

    now_iso = datetime.now(timezone.utc).isoformat()
    _apply_dynamodb_updates(
        table,
        candidate_id,
        {
            "status": "ANALYZING",
            "activity_log": _prepend_activity_log(
                existing,
                [f"{len(added_names)} Dokument(e) hinzugefügt ({', '.join(added_names)}) · Neubewertung gestartet"],
            ),
            "updated_at": now_iso,
        },
    )

    manifest_key = f"{EINGANG_PREFIX}{candidate_id}_bundle.json"
    s3_client.put_object(
        Bucket=settings.s3_bucket_name,
        Key=manifest_key,
        Body=json.dumps({"candidate_id": candidate_id, "documents": doc_keys}).encode("utf-8"),
        ContentType="application/json",
    )
    return jsonify(
        {
            "status": "QUEUED",
            "candidate_id": candidate_id,
            "added_files": added_names,
            "total_documents": len(doc_keys),
            "s3_key": manifest_key,
        }
    )


@app.post("/api/candidates/<candidate_id>/re-evaluate")
def re_evaluate_candidate(candidate_id: str) -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)

    response = table.get_item(Key={"candidate_id": candidate_id})
    existing = response.get("Item")
    if not existing:
        raise ApiError(404, "Kandidat nicht gefunden.")

    docs = _normalize_candidate_docs(existing)
    if not docs:
        raise ApiError(400, "Keine PDF-Dokumente zur Neubewertung vorhanden.")

    loaded_docs: List[tuple[str, bytes]] = []
    for doc in docs:
        obj = s3_client.get_object(Bucket=settings.s3_bucket_name, Key=doc["s3_key"])
        pdf_bytes = obj["Body"].read()
        loaded_docs.append((doc["filename"], pdf_bytes))

    if not loaded_docs:
        raise ApiError(404, "Gespeicherte PDF-Dateien wurden nicht gefunden.")

    _apply_dynamodb_updates(
        table,
        candidate_id,
        {
            "status": "ANALYZING",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    if len(loaded_docs) > 1:
        doc_keys: List[str] = []
        used_names: set[str] = set()
        for idx, (fname, pdf_bytes) in enumerate(loaded_docs, start=1):
            unique_name = fname if fname not in used_names else f"{idx}_{fname}"
            used_names.add(unique_name)
            doc_key = f"documents/{candidate_id}/{unique_name}"
            s3_client.upload_fileobj(
                io.BytesIO(pdf_bytes),
                settings.s3_bucket_name,
                doc_key,
                ExtraArgs={"ContentType": "application/pdf"},
            )
            doc_keys.append(doc_key)

        manifest_key = f"{EINGANG_PREFIX}{candidate_id}_bundle.json"
        s3_client.put_object(
            Bucket=settings.s3_bucket_name,
            Key=manifest_key,
            Body=json.dumps({"candidate_id": candidate_id, "documents": doc_keys}).encode("utf-8"),
            ContentType="application/json",
        )
        return jsonify({"status": "QUEUED", "candidate_id": candidate_id, "s3_key": manifest_key})

    fname, pdf_bytes = loaded_docs[0]
    eingang_key = f"{EINGANG_PREFIX}{candidate_id}_{fname}"
    s3_client.upload_fileobj(
        io.BytesIO(pdf_bytes),
        settings.s3_bucket_name,
        eingang_key,
        ExtraArgs={"ContentType": "application/pdf"},
    )
    return jsonify({"status": "QUEUED", "candidate_id": candidate_id, "s3_key": eingang_key})


@app.get("/api/candidates/<candidate_id>/pdf")
def get_candidate_pdf_url(candidate_id: str) -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    key = request.args.get("key")

    response = table.get_item(Key={"candidate_id": candidate_id})
    item = response.get("Item")
    if not item:
        raise ApiError(404, "Kandidat nicht gefunden.")

    allowed_keys = {item.get("s3_key")}
    for doc in item.get("documents") or []:
        if isinstance(doc, dict) and doc.get("s3_key"):
            allowed_keys.add(doc["s3_key"])
    allowed_keys.discard(None)

    s3_key = key or item.get("s3_key")
    if not s3_key or s3_key not in allowed_keys:
        raise ApiError(404, "Angefordertes PDF für diesen Kandidaten nicht gefunden.")

    filename = sanitize_filename(posixpath.basename(s3_key))
    url = s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.s3_bucket_name,
            "Key": s3_key,
            "ResponseContentType": "application/pdf",
            "ResponseContentDisposition": f'inline; filename="{filename}"',
        },
        ExpiresIn=settings.presigned_url_ttl_seconds,
    )
    return jsonify(
        {
            "candidate_id": candidate_id,
            "s3_key": s3_key,
            "url": url,
            "expires_in": settings.presigned_url_ttl_seconds,
        }
    )


@app.post("/api/assistant/generate-profile")
def rai_generate_profile() -> Response:
    settings = _resolve_settings()
    rai = get_rai_service()
    payload: RaiGenerateProfileRequest = _parse_json_body(RaiGenerateProfileRequest)
    api_key, model = _resolve_gemini_config(settings)
    if not api_key:
        raise ApiError(503, "GEMINI_API_KEY ist nicht konfiguriert.")
    try:
        generated = rai["generate_profile"](
            payload.prompt,
            current_profile=payload.current_profile,
            api_key=api_key,
            model=model,
        )
        data = generated.model_dump() if hasattr(generated, "model_dump") else dict(generated)
        return jsonify({"profile": data})
    except Exception as exc:
        raise ApiError(502, f"Rai Fehler: {exc}") from exc


@app.post("/api/assistant/candidate-help")
def rai_candidate_help() -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    rai = get_rai_service()
    payload: RaiCandidateHelpRequest = _parse_json_body(RaiCandidateHelpRequest)

    api_key, model = _resolve_gemini_config(settings)
    if not api_key:
        raise ApiError(503, "GEMINI_API_KEY ist nicht konfiguriert.")

    item = table.get_item(Key={"candidate_id": payload.candidate_id}).get("Item")
    if not item:
        raise ApiError(404, "Kandidat nicht gefunden.")

    profile = _load_profile_from_s3(s3_client, settings.s3_bucket_name)
    try:
        answer = rai["candidate_help"](
            _convert_decimals(item),
            profile,
            mode=payload.mode,
            question=payload.question,
            anonymize=payload.anonymize,
            api_key=api_key,
            model=model,
        )
        return jsonify({"answer": answer, "mode": payload.mode})
    except Exception as exc:
        raise ApiError(502, f"Rai Fehler: {exc}") from exc


@app.post("/api/assistant/pool-chat")
def rai_pool_chat() -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    rai = get_rai_service()
    payload: RaiPoolChatRequest = _parse_json_body(RaiPoolChatRequest)

    api_key, model = _resolve_gemini_config(settings)
    if not api_key:
        raise ApiError(503, "GEMINI_API_KEY ist nicht konfiguriert.")

    items = _scan_all_items(table)
    if payload.category and payload.category != "all":
        items = [i for i in items if i.get("category") == payload.category]
    items.sort(key=lambda x: x.get("score", 0), reverse=True)
    profile = _load_profile_from_s3(s3_client, settings.s3_bucket_name)

    try:
        answer = rai["pool_chat"](
            items,
            profile,
            question=payload.question,
            anonymize=payload.anonymize,
            api_key=api_key,
            model=model,
        )
        return jsonify({"answer": answer, "analyzed_candidates": len(items)})
    except Exception as exc:
        raise ApiError(502, f"Rai Fehler: {exc}") from exc


PIPELINE_STAGES = [
    "KI-Vorschlag",
    "Vorauswahl",
    "Interview",
    "Angebot",
    "Eingestellt",
    "Warteliste",
    "Abgelehnt",
]


@app.get("/api/stats")
def get_stats() -> Response:
    settings = _resolve_settings()
    table = get_dynamodb_table(settings)
    s3_client = get_s3_client(settings)
    items = _scan_all_items(table)
    counts = {
        "total": len(items),
        "top-kandidaten": 0,
        "nachpruefung": 0,
        "absage": 0,
        "fehler": 0,
        "eingang": 0,
        "injection_warnings": 0,
    }
    status_counts = {stage: 0 for stage in PIPELINE_STAGES}
    score_distribution = {"top": 0, "review": 0, "reject": 0, "error": 0}
    skill_counter: Counter[str] = Counter()
    skill_canonical: Dict[str, str] = {}

    scored: List[float] = []
    experiences: List[float] = []
    human_reviewed_count = 0
    starred_count = 0

    for item in items:
        cat = item.get("category", "")
        if cat in counts:
            counts[cat] += 1
        if item.get("prompt_injection_detected"):
            counts["injection_warnings"] += 1
        if item.get("human_reviewed") or (item.get("human_status") and item.get("human_status") != "KI-Vorschlag"):
            human_reviewed_count += 1
        if item.get("starred"):
            starred_count += 1

        h_status = item.get("human_status") or "KI-Vorschlag"
        if h_status in status_counts and item.get("status") != "ERROR":
            status_counts[h_status] += 1

        if item.get("status") == "ERROR":
            score_distribution["error"] += 1
        elif item.get("status") == "PROCESSED":
            score_val = float(item.get("score", 0) or 0)
            scored.append(score_val)
            experiences.append(float(item.get("experience_years", 0) or 0))
            if score_val >= settings.score_top_threshold:
                score_distribution["top"] += 1
            elif score_val >= settings.score_review_threshold:
                score_distribution["review"] += 1
            else:
                score_distribution["reject"] += 1

        for raw_skill in item.get("skills") or []:
            cleaned = str(raw_skill).strip()
            if not cleaned:
                continue
            key = cleaned.lower()
            skill_canonical.setdefault(key, cleaned)
            skill_counter[key] += 1

    try:
        eingang_resp = s3_client.list_objects_v2(
            Bucket=settings.s3_bucket_name,
            Prefix=EINGANG_PREFIX,
        )
        counts["eingang"] = sum(
            1
            for obj in eingang_resp.get("Contents", [])
            if not obj.get("Key", "").endswith("/")
        )
    except Exception:
        counts["eingang"] = 0

    avg_score = round(sum(scored) / len(scored), 1) if scored else 0.0
    avg_exp = round(sum(experiences) / len(experiences), 1) if experiences else 0.0
    top_skills = [
        {"skill": skill_canonical[k], "count": cnt}
        for k, cnt in skill_counter.most_common(10)
    ]

    return jsonify(
        {
            "counts": counts,
            "average_score": avg_score,
            "average_experience": avg_exp,
            "human_reviewed_count": human_reviewed_count,
            "starred_count": starred_count,
            "status_counts": status_counts,
            "score_distribution": score_distribution,
            "top_skills": top_skills,
        }
    )
