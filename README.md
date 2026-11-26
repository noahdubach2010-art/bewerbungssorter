# AI Hiring · Bewerbungs-Sorter mit automatischer Cloud-Archivierung

KI-gestütztes Bewerbermanagement-System auf AWS und lokal ausführbar mithilfe von **Terraform**, **Amazon S3**, **AWS Lambda**, **Google Gemini API (`gemini-4-hydrogen`)**, **Amazon DynamoDB** und **Flask**.

## Architektur (5-Schritte-Datenfluss)

```mermaid
flowchart LR
    U["Personalverantwortliche<br/>(Browser / Drag &amp; Drop)"] -->|1. PDF-Upload &amp; Explorer| EC2["Amazon EC2<br/>Nginx + Gunicorn + Flask"]
    EC2 -->|2. Upload nach eingang/| S3_IN["Amazon S3<br/>eingang/"]
    S3_IN -->|3. S3 ObjectCreated Event| LAMBDA["AWS Lambda<br/>(Python 3.12 · handler.py)"]
    LAMBDA -->|4. PDF + Profil-Prompt<br/>store=False| GEMINI["Google Gemini API<br/>(gemini-4-hydrogen)"]
    GEMINI -->|JSON: Score &amp; Profil| LAMBDA
    LAMBDA -->|5a. Verschieben nach Score| S3_OUT["Amazon S3 Zielordner<br/>top-kandidaten/ · nachpruefung/<br/>absage/ · fehler/"]
    LAMBDA -->|5b. Kandidatendaten speichern| DDB["Amazon DynamoDB<br/>(candidates + GSI)"]
    EC2 <-->|Abfrage &amp; Presigned PDF URL| DDB
    EC2 <-->|Presigned GET URL| S3_OUT
```

Die exportierbare Vektorgrafik für die Präsentation liegt unter [`docs/architektur.svg`](docs/architektur.svg).

## Kernfunktionen

1. **CV-Parsing & Digitale Bewerberakte:** Extrahiert automatisch Kontaktdaten, Berufserfahrung (`work_history`), Sprachen, Zertifikate, Skills und einheitliche Profile über mehrere PDFs eines Bewerbers (Anschreiben + Lebenslauf + Zeugnisse).
2. **Smartes Skill-Matching & Kriterien-Abgleich:** Konfigurierbare Berufsvorlagen oder eigene Stellenprofile mit Muss-, Wunsch- und Bonus-Kriterien, Haupt-Score (`0–100`), Score-Begründung und 4 Unter-Scores.
3. **Bias-Reduktion & Anonymisiertes Screening:** Optionaler bias-freier KI-Scan (ignoriert Fotos, Alter, Geschlecht, Herkunft) sowie UI-Blind-Modus im Explorer.
4. **Prompt-Injection-Schutz:** Zweistufige Erkennung (Heuristik-Scan + gehärtete System-Instruktion) gegen manipulierte Lebenslauf-PDFs.
5. **Human-in-the-Loop & Kandidaten-Vergleich:** Manuelle Anpassung von Recruiting-Status, Ordner-Kategorie, Score, Skill-Tags und internen Notizen sowie Side-by-Side-Vergleich, Neubewertung und automatischem Status-Polling nach dem Upload.
6. **KI-Assistent „Rai“:** Generiert Stellenprofile inkl. Stellenanzeigen-Entwurf, individuelle Interviewfragen, Einladungs- bzw. Absage-E-Mails und beantwortet Fragen über den Bewerberpool (`store=False`).

## Automatisches Routing

- Upload-Eingang: `eingang/`
- `>= 80` → `top-kandidaten/`
- `50–79` → `nachpruefung/`
- `< 50` → `absage/`
- Fehlerhafte Dateien → `fehler/`

## Lokale Tests & Live-Demo (ohne AWS-Account)

### 1. Automatisierte Unit-Tests
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r lambda/requirements.txt -r webapp/requirements.txt pytest python-dotenv
pytest
```

### 2. Lokale End-to-End-Demo (mit echter Gemini-API)
Simuliert S3 (`.local_demo/s3/`) und DynamoDB (`.local_demo/dynamodb.json`) lokal und führt beim Upload in `eingang/` automatisch den echten Lambda-Handler inklusive Gemini-PDF-Analyse aus:
```powershell
.\.venv\Scripts\python.exe .\scripts\run_local_demo.py
```
Danach im Browser öffnen: `http://127.0.0.1:8000`

## Deployment (AWS)

1. `infra/terraform.tfvars.example` nach `infra/terraform.tfvars` kopieren und `gemini_api_key` eintragen.
   - **Hinweis für AWS Academy Learner Lab:**
     - `aws_region = "us-east-1"` setzen
     - `create_iam_roles = false` setzen
     - `existing_lambda_role_arn` (z. B. `arn:aws:iam::<ACCOUNT_ID>:role/LabRole`) und `existing_ec2_instance_profile_name = "LabInstanceProfile"` eintragen.
2. Lambda-Deployment-Paket bauen:
   ```powershell
   .\scripts\build_lambda.ps1
   ```
3. Infrastruktur provisionieren:
   ```powershell
   .\scripts\tf.ps1 init
   .\scripts\tf.ps1 plan
   .\scripts\tf.ps1 apply
   ```
4. Die ausgegebene `webapp_url` im Browser öffnen.
