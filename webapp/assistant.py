"""Rai AI Recruiting Assistant powered by Gemini (store=False, privacy-preserving)."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Literal, Optional

from google import genai
from pydantic import BaseModel, Field

VALID_CRITERION_TYPES = ("Skill", "Zertifikat", "Präferenz", "Sprache", "Erfahrung")
VALID_PRIORITIES = ("Muss", "Wunsch", "Bonus")

_MARKDOWN_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)
_HASHTAG_RE = re.compile(r"(?<!\w)#[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß0-9_-]*")


def clean_plain_text(text: str, *, preserve_bullets: bool = True) -> str:
    """Remove raw Markdown syntax (#, **, __, backticks) and #Hashtags while keeping C#/F# intact."""
    if not text:
        return ""
    raw = str(text).replace("\r\n", "\n").replace("\r", "\n")
    cleaned_lines: List[str] = []
    for line in raw.split("\n"):
        # Skip pure markdown horizontal rules (---, ***, ___)
        if re.match(r"^\s*[-*_]{3,}\s*$", line):
            continue
        # Strip leading markdown heading markers (#, ##, ###, ####, ...)
        out = re.sub(r"^\s*#{1,6}\s*", "", line)
        # Strip inline bold / italic / code markers
        out = re.sub(r"\*\*(.+?)\*\*", r"\1", out)
        out = re.sub(r"__(.+?)__", r"\1", out)
        out = re.sub(r"`([^`]+)`", r"\1", out)
        # Strip stray standalone * markers around words (e.g. *Text*) without breaking bullet starts
        out = re.sub(r"(?<!\S)\*([^*\n]+?)\*(?!\S)", r"\1", out)
        # Remove social-media hashtags (#Recruiting, #Python) while keeping C#, F#
        out = _HASHTAG_RE.sub("", out)
        if preserve_bullets:
            out = re.sub(r"^\s*[-*•]\s+", "• ", out)
        else:
            out = re.sub(r"^\s*[-*•]\s+", "", out)
        # Collapse extra spaces inside the line (keeping indentation clean)
        out = re.sub(r"[ \t]{2,}", " ", out).strip()
        cleaned_lines.append(out)

    result = "\n".join(cleaned_lines)
    if preserve_bullets:
        # Ensure inline bullet points and standard job-ad section headers start on clean new lines
        result = re.sub(r"[ \t]+•[ \t]+", "\n• ", result)
        result = re.sub(
            r"(?<=[^\n])\s+(?=(?:Deine Aufgaben|Ihre Aufgaben|Aufgaben|Dein Profil|Ihr Profil|Das bringst du mit|Was du mitbringst|Anforderungen|Was wir bieten|Das bieten wir(?: dir)?|Unser Angebot|Interessiert\?|Wir freuen uns)\s*:?)",
            "\n\n",
            result,
        )
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def _normalize_criterion_type(raw_type: Any) -> Literal["Skill", "Zertifikat", "Präferenz", "Sprache", "Erfahrung"]:
    val = str(raw_type or "").strip().lower()
    if val in {"skill", "skills", "fachkompetenz", "technisch", "kompetenz", "tool", "tools"}:
        return "Skill"
    if val in {"zertifikat", "zertifikate", "ausbildung", "diplom", "abschluss", "bildung", "führerausweis"}:
        return "Zertifikat"
    if val in {"sprache", "sprachen", "sprachkenntnisse", "language"}:
        return "Sprache"
    if val in {"erfahrung", "berufserfahrung", "praxis", "experience"}:
        return "Erfahrung"
    if val in {"präferenz", "praeferenz", "soft skill", "softskill", "arbeitsweise", "persönlichkeit"}:
        return "Präferenz"
    for valid in VALID_CRITERION_TYPES:
        if valid.lower() == val:
            return valid  # type: ignore[return-value]
    return "Skill"


def _normalize_priority(raw_priority: Any) -> Literal["Muss", "Wunsch", "Bonus"]:
    val = str(raw_priority or "").strip().lower()
    if val in {"muss", "must", "must-have", "pflicht", "zwingend", "erforderlich", "hoch"}:
        return "Muss"
    if val in {"bonus", "nice-to-have", "nice to have", "plus", "vorteil", "optional"}:
        return "Bonus"
    return "Wunsch"


def _parse_and_clean_generated_profile(raw_output: str) -> GeneratedJobProfile:
    """Parse JSON from Gemini defensively, normalize enum values, and strip Markdown/hashtags."""
    stripped = _MARKDOWN_FENCE_RE.sub("", (raw_output or "").strip())
    # Extract outer JSON object if wrapped in stray prose
    if not stripped.startswith("{"):
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start != -1 and end != -1 and end > start:
            stripped = stripped[start : end + 1]

    data = json.loads(stripped)
    if not isinstance(data, dict):
        raise ValueError("Ungültige JSON-Antwort von Rai.")

    title = clean_plain_text(str(data.get("job_title") or ""), preserve_bullets=False)[:120].strip()
    if len(title) < 2:
        title = "Benutzerdefinierte Position"

    description = clean_plain_text(str(data.get("custom_description") or ""), preserve_bullets=False)[:1500].strip()
    job_ad = clean_plain_text(str(data.get("job_ad_draft") or ""), preserve_bullets=True).strip()

    raw_criteria = data.get("criteria") if isinstance(data.get("criteria"), list) else []
    cleaned_criteria: List[GeneratedCriterion] = []
    seen_labels: set[str] = set()
    for item in raw_criteria:
        if not isinstance(item, dict):
            continue
        label = clean_plain_text(str(item.get("label") or ""), preserve_bullets=False)[:200].strip()
        if not label:
            continue
        key = label.lower()
        if key in seen_labels:
            continue
        seen_labels.add(key)
        cleaned_criteria.append(
            GeneratedCriterion(
                type=_normalize_criterion_type(item.get("type")),
                label=label,
                priority=_normalize_priority(item.get("priority")),
            )
        )
        if len(cleaned_criteria) >= 15:
            break

    return GeneratedJobProfile(
        job_title=title,
        custom_description=description,
        criteria=cleaned_criteria,
        job_ad_draft=job_ad,
    )


class GeneratedCriterion(BaseModel):
    type: Literal["Skill", "Zertifikat", "Präferenz", "Sprache", "Erfahrung"] = "Skill"
    label: str = Field(min_length=1, max_length=200)
    priority: Literal["Muss", "Wunsch", "Bonus"] = "Wunsch"


class GeneratedJobProfile(BaseModel):
    job_title: str = Field(min_length=2, max_length=120)
    custom_description: str = Field(default="", max_length=1500)
    criteria: List[GeneratedCriterion] = Field(default_factory=list, max_length=15)
    job_ad_draft: str = Field(
        default="",
        description="Strukturierter Entwurf für eine moderne Stellenanzeige auf Deutsch.",
    )


def _rai_profile_response_schema() -> Dict[str, Any]:
    """Strict JSON schema for Gemini structured output ensuring criteria and all fields are always returned."""
    return {
        "type": "object",
        "properties": {
            "job_title": {
                "type": "string",
                "description": "Präzise, genderfaire Zielposition auf Deutsch (ohne Markdown oder Hashtags).",
            },
            "custom_description": {
                "type": "string",
                "description": "Kurze, klare Beschreibung des Aufgabenbereichs (2 bis 3 Sätze, reiner Klartext ohne Markdown).",
            },
            "criteria": {
                "type": "array",
                "minItems": 1,
                "maxItems": 12,
                "description": "Konkrete, kompakte Bewertungskriterien (Skills, Zertifikate, Sprachen, Erfahrung, Präferenzen).",
                "items": {
                    "type": "object",
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["Skill", "Zertifikat", "Präferenz", "Sprache", "Erfahrung"],
                        },
                        "label": {
                            "type": "string",
                            "description": "Kurze, prägnante Bezeichnung des Kriteriums (z. B. 'AWS (EC2, S3, IAM)', 'Deutsch C1').",
                        },
                        "priority": {
                            "type": "string",
                            "enum": ["Muss", "Wunsch", "Bonus"],
                        },
                    },
                    "required": ["type", "label", "priority"],
                },
            },
            "job_ad_draft": {
                "type": "string",
                "description": "Strukturierter Stellenanzeigen-Entwurf auf Deutsch im reinen Klartext (ohne #, **, __ oder #Hashtags).",
            },
        },
        "required": ["job_title", "custom_description", "criteria", "job_ad_draft"],
    }


def _build_pii_patterns(candidate: Dict[str, Any]) -> List[tuple[re.Pattern[str], bool]]:
    entries: List[tuple[str, bool]] = []
    raw_name = str(candidate.get("name") or "").strip()
    if raw_name and raw_name.lower() not in {"unbekannt", "nicht angegeben"}:
        entries.append((raw_name, True))
        for part in re.split(r"[\s,]+", raw_name):
            cleaned = part.strip()
            if len(cleaned) >= 3:
                entries.append((cleaned, True))

    for key in ("email", "phone"):
        val = str(candidate.get(key) or "").strip()
        if val and val.lower() not in {"nicht angegeben", "unbekannt"}:
            entries.append((val, False))

    raw_loc = str(candidate.get("location") or "").strip()
    if raw_loc and raw_loc.lower() not in {"nicht angegeben", "unbekannt"}:
        entries.append((raw_loc, False))
        for part in re.split(r"[,/;\s]+", raw_loc):
            cleaned = part.strip()
            if len(cleaned) >= 3 and cleaned.lower() not in {"nicht", "angegeben", "unbekannt"}:
                entries.append((cleaned, False))

    work_hist = candidate.get("work_history")
    if isinstance(work_hist, list):
        for w in work_hist:
            if not isinstance(w, dict):
                continue
            comp = str(w.get("company") or "").strip()
            if len(comp) >= 4 and comp.lower() not in {"nicht angegeben", "unbekannt"}:
                entries.append((comp, False))
                without_parens = re.sub(r"\s*\([^)]*\)", "", comp).strip()
                if len(without_parens) >= 4:
                    entries.append((without_parens, False))
                core_comp = re.sub(
                    r"\b(?:AG|GmbH|SA|Sàrl|SARL|Inc\.?|Ltd\.?|LLC|SE|KG|UG|Co\.?)\b",
                    "",
                    without_parens,
                    flags=re.IGNORECASE,
                ).strip()
                if len(core_comp) >= 4:
                    entries.append((core_comp, False))
                for m in re.finditer(r"\(([^)]+)\)", comp):
                    for part in re.split(r"[,/;\s]+", m.group(1)):
                        cleaned = part.strip()
                        if len(cleaned) >= 3:
                            entries.append((cleaned, False))

    # Deduplicate and sort longest first so full name matches before partial tokens
    seen: set[str] = set()
    ordered: List[tuple[str, bool]] = []
    for tok, is_name in sorted(entries, key=lambda x: len(x[0]), reverse=True):
        if tok.lower() in seen:
            continue
        seen.add(tok.lower())
        ordered.append((tok, is_name))

    patterns: List[tuple[re.Pattern[str], bool]] = []
    for tok, is_name in ordered:
        escaped = re.escape(tok)
        prefix = r"(?<!\w)" if tok and tok[0].isalnum() else ""
        suffix = r"(?!\w)" if tok and tok[-1].isalnum() else ""
        patterns.append((re.compile(f"{prefix}{escaped}{suffix}", re.IGNORECASE), is_name))
    return patterns


def _redact_value(value: Any, patterns: List[tuple[re.Pattern[str], bool]], alias: str) -> Any:
    if not patterns:
        return value
    if isinstance(value, str):
        text = value
        for pat, is_name in patterns:
            text = pat.sub(alias if is_name else "[Anonymisiert]", text)
        return text
    if isinstance(value, list):
        return [_redact_value(item, patterns, alias) for item in value]
    if isinstance(value, dict):
        return {k: _redact_value(v, patterns, alias) for k, v in value.items()}
    return value


def _sanitized_candidate_view(
    candidate: Dict[str, Any],
    anonymize: bool = False,
    alias: str = "Kandidat",
) -> Dict[str, Any]:
    patterns = _build_pii_patterns(candidate) if anonymize else []

    def mask(val: Any) -> Any:
        return _redact_value(val, patterns, alias) if anonymize else val

    return {
        "candidate_id": candidate.get("candidate_id", ""),
        "name": alias if anonymize else candidate.get("name", "Unbekannt"),
        "headline": mask(candidate.get("headline", "")),
        "location": "[Anonymisiert]" if anonymize else candidate.get("location", ""),
        "score": candidate.get("score", 0),
        "ai_score": candidate.get("ai_score", candidate.get("score", 0)),
        "category": candidate.get("category", ""),
        "human_status": candidate.get("human_status", "KI-Vorschlag"),
        "evaluated_role": candidate.get("evaluated_role", ""),
        "experience_years": candidate.get("experience_years", 0),
        "education": mask(candidate.get("education", "")),
        "skills": candidate.get("skills", []),
        "matched_skills": candidate.get("matched_skills", []),
        "languages": candidate.get("languages", []),
        "certifications": mask(candidate.get("certifications", [])),
        "work_history": mask(candidate.get("work_history", [])),
        "strengths": mask(candidate.get("strengths", [])),
        "gaps": mask(candidate.get("gaps", [])),
        "sub_scores": mask(candidate.get("sub_scores", [])),
        "criteria_matches": mask(candidate.get("criteria_matches", [])),
        "summary": mask(candidate.get("summary", "")),
        "score_rationale": mask(candidate.get("score_rationale", "")),
        "human_notes": mask(candidate.get("human_notes", "")),
        "prompt_injection_detected": bool(candidate.get("prompt_injection_detected", False)),
        "prompt_injection_notes": mask(candidate.get("prompt_injection_notes", "")),
    }


def generate_job_profile_with_rai(
    prompt: str,
    *,
    current_profile: Optional[Dict[str, Any]] = None,
    api_key: str,
    model: str = "gemini-3.8-flash",
) -> GeneratedJobProfile:
    """Generate or refine a structured job profile, criteria list, and clean plain-text job ad draft."""
    if not api_key:
        raise ValueError("GEMINI_API_KEY ist nicht konfiguriert.")

    profile_context = ""
    if isinstance(current_profile, dict) and (
        str(current_profile.get("job_title") or "").strip()
        or current_profile.get("criteria")
    ):
        compact_current = {
            "job_title": str(current_profile.get("job_title") or "").strip(),
            "custom_description": str(current_profile.get("custom_description") or "").strip(),
            "criteria": [
                {
                    "type": str(c.get("type") or "Skill"),
                    "label": str(c.get("label") or "").strip(),
                    "priority": str(c.get("priority") or "Wunsch"),
                }
                for c in (current_profile.get("criteria") or [])
                if isinstance(c, dict) and str(c.get("label") or "").strip()
            ][:15],
        }
        profile_context = (
            "\n\nAktuell geladenes Stellenprofil (nur übernehmen/ergänzen, wenn der Nutzer bestehende "
            "Skills oder Kriterien hinzufügen, ändern oder entfernen möchte; bei einer neuen Rolle "
            "komplett neu erstellen):\n"
            + json.dumps(compact_current, ensure_ascii=False, indent=2)
        )

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=model,
        system_instruction=(
            "Du bist Rai, der KI-Recruiting-Assistent für Schweizer und DACH-Unternehmen. "
            "Erstelle oder aktualisiere aus der Anfrage ein präzises, praxisnahes Stellenprofil mit "
            "Zielposition, kurzer Stellenbeschreibung (Kontext), kompakten Muss-, Wunsch- und "
            "Bonus-Kriterien (Typen: Skill, Zertifikat, Sprache, Erfahrung, Präferenz) sowie einem "
            "ansprechenden Stellenanzeigen-Entwurf auf Deutsch.\n"
            "WICHTIGE REGELN:\n"
            "1. Extrahiere ALLE im Nutzertext genannten Skills, Tools, Sprachen, Zertifikate oder "
            "Erfahrungen direkt als eigene, prägnante Einträge in 'criteria' (ideal 5 bis 10 Kriterien, "
            "kurze klare Formulierungen ohne lange Sätze).\n"
            "2. Wenn ein bestehendes Stellenprofil mitgegeben wurde und der Nutzer nur Skills oder "
            "Kriterien ergänzen, priorisieren oder entfernen will (z. B. 'Füge Docker und Englisch B2 hinzu'), "
            "behalte Zielposition, Kontext und bestehende Kriterien bei und ergänze bzw. aktualisiere sie sauber.\n"
            "3. Wenn der Nutzer eine neue Stelle oder einen anderen Beruf beschreibt, erstelle ein komplett "
            "neues passendes Stellenprofil.\n"
            "4. FORMATIERUNG: Verwende KEINERLEI Markdown-Sonderzeichen wie #, ##, ###, **, __, Backticks "
            "und KEINE #Hashtags in irgendeinem Feld (auch nicht im Stellenanzeigen-Entwurf). "
            "Nutze ausschliesslich sauberen Klartext mit klaren Absätzen und einfachen Aufzählungspunkten (•).\n"
            "5. Verwende genderfaire, diskriminierungsfreie Sprache."
        ),
        input=(
            f"Nutzer-Anfrage:\n{prompt.strip()}{profile_context}"
        ),
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": _rai_profile_response_schema(),
        },
        store=False,
    )
    if not interaction.output_text:
        raise RuntimeError("Rai konnte kein Stellenprofil generieren.")
    return _parse_and_clean_generated_profile(interaction.output_text)


def assist_on_candidate(
    candidate: Dict[str, Any],
    job_profile: Dict[str, Any],
    *,
    mode: str,
    question: str = "",
    anonymize: bool = False,
    api_key: str,
    model: str = "gemini-3.8-flash",
) -> str:
    """Generate interview questions, invite/rejection emails, or answer HR questions for one candidate."""
    if not api_key:
        raise ValueError("GEMINI_API_KEY ist nicht konfiguriert.")

    view = _sanitized_candidate_view(candidate, anonymize=anonymize, alias="Kandidat:in")
    context_json = json.dumps(
        {"job_profile": job_profile, "candidate": view},
        ensure_ascii=False,
        indent=2,
    )

    mode_prompts = {
        "interview_questions": (
            "Erstelle 6 gezielte, strukturierte Interviewfragen für diesen Kandidaten "
            "auf Basis der vorhandenen Stärken, offenen Lücken und Muss-Kriterien. "
            "Gliedere in Fachfragen, Praxisbeispiele und Abklärung offener Punkte."
        ),
        "invite_email": (
            "Formuliere eine freundliche, professionelle Einladung zum Erstgespräch "
            "auf Deutsch (inkl. Betreffzeile) passend zum Stellenprofil und den Stärken."
        ),
        "reject_email": (
            "Formuliere eine wertschätzende, DSGVO-konforme und respektvolle Absage-E-Mail "
            "auf Deutsch (inkl. Betreffzeile), ohne diskriminierende Gründe zu nennen."
        ),
        "custom": question.strip() or "Gib eine kurze Gesamteinschätzung für das HR-Team.",
    }
    task = mode_prompts.get(mode, mode_prompts["custom"])

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=model,
        system_instruction=(
            "Du bist Rai, ein professioneller KI-Recruiting-Assistent (Human-in-the-Loop). "
            "Stütze dich ausschliesslich auf die strukturierten Profildaten. Antworte klar, "
            "präzise und direkt einsetzbar auf Deutsch. "
            "Verwende KEINE Markdown-Sonderzeichen (#, ##, ###, **, __, Backticks) und KEINE #Hashtags – "
            "schreibe sauberen, gut gegliederten Klartext mit Absätzen, Nummerierungen oder Aufzählungspunkten (•)."
        ),
        input=f"Aufgabe:\n{task}\n\nKontextdaten (JSON):\n{context_json}",
        store=False,
    )
    if not interaction.output_text:
        raise RuntimeError("Rai lieferte keine Antwort zurück.")
    return clean_plain_text(interaction.output_text, preserve_bullets=True)


def chat_with_pool(
    candidates: List[Dict[str, Any]],
    job_profile: Dict[str, Any],
    *,
    question: str,
    anonymize: bool = False,
    api_key: str,
    model: str = "gemini-3.8-flash",
) -> str:
    """Answer recruiter questions across the candidate pool."""
    if not api_key:
        raise ValueError("GEMINI_API_KEY ist nicht konfiguriert.")

    pool_views = [
        _sanitized_candidate_view(c, anonymize=anonymize, alias=f"Kandidat #{idx}")
        for idx, c in enumerate(candidates[:25], start=1)
    ]
    context_json = json.dumps(
        {"job_profile": job_profile, "candidates_count": len(candidates), "candidates": pool_views},
        ensure_ascii=False,
        indent=2,
    )

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=model,
        system_instruction=(
            "Du bist Rai, der KI-Recruiting-Assistent für Bewerber-Analytics und Talent-Auswahl. "
            "Beantworte Fragen des HR-Teams faktenbasiert anhand der übergebenen Kandidatendaten. "
            "Weise auf Risiken (z. B. fehlende Muss-Kriterien oder erkannte Prompt-Injections) klar hin "
            "und betone bei Empfehlungen das Human-in-the-Loop-Prinzip. Antworte auf Deutsch. "
            "Verwende KEINE Markdown-Sonderzeichen (#, ##, ###, **, __, Backticks) und KEINE #Hashtags – "
            "schreibe sauberen, übersichtlichen Klartext mit klaren Abschnitten und Aufzählungspunkten (•)."
        ),
        input=f"HR-Frage:\n{question.strip()}\n\nBewerberpool (JSON):\n{context_json}",
        store=False,
    )
    if not interaction.output_text:
        raise RuntimeError("Rai lieferte keine Antwort zurück.")
    return clean_plain_text(interaction.output_text, preserve_bullets=True)