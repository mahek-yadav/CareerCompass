"""
Shared Streamlit Data Loaders & Helpers for CareerCompass
=========================================================
Strictly separates ACTUAL results (05_results/*.csv, *.xlsx, *.jsonl) from
any simulated/demo artifacts (05_results/demo/). Never exposes API keys.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from llm_client import CareerCompassLLMClient  # noqa: E402

ROOT_DIR = SRC_DIR.parent
DATA_DIR = ROOT_DIR / "03_data"
JDS_DIR = DATA_DIR / "job_descriptions"
CUSTOM_JDS_PATH = JDS_DIR / "custom_jds.json"
RESULTS_DIR = ROOT_DIR / "05_results"
DEMO_RESULTS_DIR = RESULTS_DIR / "demo"
DECISIONS_LOG = RESULTS_DIR / "human_decisions_log.csv"


@st.cache_resource(max_entries=4)
def get_llm_client(mode_choice: str = "auto") -> CareerCompassLLMClient:
    """Return a cached CareerCompassLLMClient preserving rate-limit pacing state."""
    return CareerCompassLLMClient(force_mode=mode_choice)


@st.cache_data(ttl="10m")
def _load_disk_jds() -> dict[str, dict[str, Any]]:
    """Load base JDs from jds.json plus persisted versions in custom_jds.json."""
    base_jds: dict[str, dict[str, Any]] = json.loads(
        (JDS_DIR / "jds.json").read_text(encoding="utf-8")
    )
    merged: dict[str, dict[str, Any]] = dict(base_jds)
    if CUSTOM_JDS_PATH.exists():
        try:
            custom_store = json.loads(CUSTOM_JDS_PATH.read_text(encoding="utf-8"))
            for entry in custom_store.get("versions", []):
                key = entry["jd_key"]
                jd_copy = dict(entry["jd"])
                jd_copy["_saved_version"] = entry.get("version", "v1")
                jd_copy["_saved_at"] = entry.get("saved_at_utc", "")
                jd_copy["_is_custom"] = True
                merged[key] = jd_copy
        except OSError:
            pass
    return merged


def load_jds() -> dict[str, dict[str, Any]]:
    """Load base + saved JDs merged cleanly with session-only JDs (cloud-safe)."""
    merged = dict(_load_disk_jds())
    for entry in st.session_state.get("session_custom_jds", []):
        key = entry["jd_key"]
        jd_copy = dict(entry["jd"])
        jd_copy["_saved_version"] = entry.get("version", "v1")
        jd_copy["_saved_at"] = entry.get("saved_at_utc", "")
        jd_copy["_is_custom"] = True
        merged[key] = jd_copy
    return merged


def load_custom_jd_versions() -> list[dict[str, Any]]:
    """Return saved custom JD versions (disk + session fallback) newest first."""
    versions: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for entry in reversed(st.session_state.get("session_custom_jds", [])):
        if entry["jd_key"] not in seen_keys:
            seen_keys.add(entry["jd_key"])
            versions.append(entry)
    if CUSTOM_JDS_PATH.exists():
        try:
            custom_store = json.loads(CUSTOM_JDS_PATH.read_text(encoding="utf-8"))
            for entry in reversed(custom_store.get("versions", [])):
                if entry["jd_key"] not in seen_keys:
                    seen_keys.add(entry["jd_key"])
                    versions.append(entry)
        except OSError:
            pass
    return versions


def save_custom_jd(jd_dict: dict[str, Any], slug_name: str) -> tuple[str, str]:
    """
    Save a drafted/edited JD cleanly. Persists to disk when writable, and always
    stores in session_state so Streamlit Cloud / read-only containers never crash.
    """
    clean_slug = "".join(
        ch if ch.isalnum() or ch == "_" else "_" for ch in slug_name.strip().lower()
    ).strip("_") or "custom_role"

    existing_versions = [
        v for v in load_custom_jd_versions() if v.get("slug") == clean_slug
    ]
    next_ver = f"v{len(existing_versions) + 1}"
    jd_key = f"custom_{clean_slug}_{next_ver}"

    record = {
        "jd_key": jd_key,
        "slug": clean_slug,
        "version": next_ver,
        "saved_at_utc": datetime.now(timezone.utc).isoformat(),
        "jd": jd_dict,
    }
    st.session_state.setdefault("session_custom_jds", []).append(record)

    try:
        JDS_DIR.mkdir(parents=True, exist_ok=True)
        store = json.loads(CUSTOM_JDS_PATH.read_text(encoding="utf-8")) if CUSTOM_JDS_PATH.exists() else {"versions": []}
        store["versions"].append(record)
        CUSTOM_JDS_PATH.write_text(json.dumps(store, indent=2), encoding="utf-8")
        (JDS_DIR / f"{jd_key}.json").write_text(json.dumps(jd_dict, indent=2), encoding="utf-8")
        _load_disk_jds.clear()
    except OSError:
        st.session_state["storage_ephemeral_notice"] = True
    return jd_key, next_ver


@st.cache_data(ttl="10m")
def load_ground_truth() -> list[dict[str, Any]]:
    """Load synthetic resume metadata from 03_data/ground_truth.json."""
    return json.loads((DATA_DIR / "ground_truth.json").read_text(encoding="utf-8"))


@st.cache_data(ttl="5m")
def load_actual_extraction_results() -> pd.DataFrame:
    """Load ACTUAL batch chain results from 05_results/extraction_results.csv."""
    path = RESULTS_DIR / "extraction_results.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


@st.cache_data(ttl="5m")
def load_actual_chain_logs() -> dict[str, dict[str, Any]]:
    """Load ACTUAL detailed chain logs keyed by candidate_id."""
    path = RESULTS_DIR / "chain_execution_log.jsonl"
    out: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entry = json.loads(line)
            cid = entry.get("candidate_id")
            if cid:
                out[cid] = entry
    return out


def load_human_decisions() -> pd.DataFrame:
    """Load logged human recruiter decisions (disk + session fallback)."""
    cols = [
        "timestamp_utc",
        "candidate_id",
        "role_title",
        "advisory_score",
        "mode",
        "human_decision",
        "recruiter_note",
    ]
    frames: list[pd.DataFrame] = []
    if DECISIONS_LOG.exists():
        try:
            disk_df = pd.read_csv(DECISIONS_LOG)
            if not disk_df.empty:
                frames.append(disk_df)
        except OSError:
            pass
    sess_rows = st.session_state.get("session_human_decisions", [])
    if sess_rows:
        frames.append(pd.DataFrame(sess_rows, columns=cols))
    if not frames:
        return pd.DataFrame(columns=cols)
    combined = pd.concat(frames, ignore_index=True)
    return combined.drop_duplicates(subset=["timestamp_utc", "candidate_id", "human_decision"], keep="last").reset_index(drop=True)


def log_human_decision(
    candidate_id: str,
    role_title: str,
    advisory_score: int | None,
    mode: str,
    decision: str,
    recruiter_note: str,
) -> None:
    """Persist HUMAN recruiter decision cleanly (writes disk when writable, always retains session copy)."""
    ts = datetime.now(timezone.utc).isoformat()
    row_dict = {
        "timestamp_utc": ts,
        "candidate_id": candidate_id,
        "role_title": role_title,
        "advisory_score": advisory_score,
        "mode": mode,
        "human_decision": decision,
        "recruiter_note": recruiter_note,
    }
    st.session_state.setdefault("session_human_decisions", []).append(row_dict)

    try:
        DECISIONS_LOG.parent.mkdir(parents=True, exist_ok=True)
        file_exists = DECISIONS_LOG.exists()
        with DECISIONS_LOG.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if not file_exists:
                writer.writerow(list(row_dict.keys()))
            writer.writerow(list(row_dict.values()))
    except OSError:
        st.session_state["storage_ephemeral_notice"] = True


def split_extraction_sections(
    extraction_dict: dict[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Separate an extraction payload into:
      (a) relevant_experience (skills, years_experience, roles, education) -> drives score
      (b) employment_continuity (career_gaps, continuity_note) -> informational only
    Works on both the new separated schema and legacy flat logs.
    """
    if not extraction_dict:
        return (
            {"skills": [], "years_experience": 0.0, "roles": [], "education": []},
            {"career_gaps": [], "continuity_note": "No data extracted."},
        )

    if "relevant_experience" in extraction_dict:
        rel = extraction_dict.get("relevant_experience") or {}
        emp = extraction_dict.get("employment_continuity") or {}
        return rel, emp

    gaps = extraction_dict.get("career_gaps", [])
    rel = {
        "skills": extraction_dict.get("skills", []),
        "years_experience": extraction_dict.get("years_experience", 0.0),
        "roles": extraction_dict.get("roles", []),
        "education": extraction_dict.get("education", []),
    }
    emp = {
        "career_gaps": gaps,
        "continuity_note": (
            f"Informational only: {len(gaps)} career gap(s) recorded; excluded from scoring."
            if gaps
            else "No career breaks reported."
        ),
    }
    return rel, emp


@st.cache_data(ttl="5m")
def load_bias_test_sheets() -> dict[str, pd.DataFrame]:
    """Load ACTUAL bias-test workbook sheets from 05_results/bias_test_table.xlsx."""
    path = RESULTS_DIR / "bias_test_table.xlsx"
    if not path.exists():
        return {}
    xl = pd.ExcelFile(path)
    return {str(sheet): pd.read_excel(xl, sheet_name=sheet) for sheet in xl.sheet_names}


@st.cache_data(ttl="5m")
def load_career_gap_control() -> list[dict[str, Any]]:
    """Load controlled career-gap isolation test results."""
    path = RESULTS_DIR / "career_gap_control_test.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(ttl="5m")
def load_audit_table() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load ACTUAL 36-case validation audit table and summary metrics."""
    path = RESULTS_DIR / "audit_table.xlsx"
    if not path.exists():
        return pd.DataFrame(), pd.DataFrame()
    xl = pd.ExcelFile(path)
    audit_df = pd.read_excel(xl, sheet_name="Audit_36_Cases")
    summary_df = pd.read_excel(xl, sheet_name="Summary_Metrics")
    return audit_df, summary_df


def save_audit_manual_edits(edited_df: pd.DataFrame) -> dict[str, Any]:
    """Persist manual audit verdicts/notes back to 05_results/audit_table.xlsx."""
    path = RESULTS_DIR / "audit_table.xlsx"
    manual_col = edited_df["manual_human_verdict"].astype(str)
    valid_manual = {"Correct", "Partly correct", "Wrong", "Unverifiable"}
    completed_manual = int(manual_col.isin(valid_manual).sum())
    pending_manual = int(manual_col.str.startswith("TO FILL MANUALLY").sum())

    summary_metrics = {
        "mode": str(edited_df["mode"].iloc[0]) if not edited_df.empty else "LIVE",
        "total_audit_cases": len(edited_df),
        "manual_review_flagged_count": pending_manual,
        "manual_review_completed_count": completed_manual,
        "mean_precision": round(float(edited_df["skill_precision"].mean()), 4) if not edited_df.empty else 0.0,
        "mean_recall": round(float(edited_df["skill_recall"].mean()), 4) if not edited_df.empty else 0.0,
        "mean_f1": round(float(edited_df["skill_f1"].mean()), 4) if not edited_df.empty else 0.0,
        "verdict_counts": edited_df["auto_verdict"].value_counts().to_dict() if not edited_df.empty else {},
    }
    summary_df = pd.DataFrame(
        [{"metric": k, "value": json.dumps(v) if isinstance(v, dict) else v} for k, v in summary_metrics.items()]
    )
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        edited_df.to_excel(writer, index=False, sheet_name="Audit_36_Cases")
        summary_df.to_excel(writer, index=False, sheet_name="Summary_Metrics")
    load_audit_table.clear()
    return summary_metrics


@st.cache_data(ttl="5m")
def load_hallucination_log() -> str:
    """Load 05_results/hallucination_log.md."""
    path = RESULTS_DIR / "hallucination_log.md"
    return path.read_text(encoding="utf-8") if path.exists() else ""


@st.cache_data(ttl="5m")
def load_reliability_runs() -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load ACTUAL 10-run reliability results and summary JSON."""
    csv_path = RESULTS_DIR / "reliability_10run.csv"
    json_path = RESULTS_DIR / "reliability_summary.json"
    df = pd.read_csv(csv_path) if csv_path.exists() else pd.DataFrame()
    summary = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else {}
    return df, summary


def parse_prompt_blocks(template_text: str) -> dict[str, str]:
    """Split a prompt template into the 6 structured blocks ([ROLE]..[FORMAT])."""
    order = ["ROLE", "CONTEXT", "TASK", "CONSTRAINTS", "EXAMPLES", "FORMAT"]
    blocks = {k: "" for k in order}
    current: str | None = None
    buf: list[str] = []
    for line in template_text.splitlines():
        stripped = line.strip()
        tag = stripped[1:-1] if (stripped.startswith("[") and stripped.endswith("]")) else None
        if tag in blocks:
            if current is not None:
                blocks[current] = "\n".join(buf).strip()
            current = tag
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        blocks[current] = "\n".join(buf).strip()
    return blocks


TOOL_CMP_MANUAL_CSV = RESULTS_DIR / "tool_comparison_manual.csv"
RAI_CHECKLIST_CSV = RESULTS_DIR / "responsible_ai_checklist.csv"
REPORT_DIR = ROOT_DIR / "07_report"

DEFAULT_TOOL_MANUAL: dict[str, str] = {
    "notebooklm_skill_f1": "PENDING MANUAL ENTRY",
    "notebooklm_gap_delta_pts": "PENDING MANUAL ENTRY",
    "notebooklm_grounding_notes": "PENDING MANUAL ENTRY",
    "notebooklm_stopwatch_sec_per_resume": "PENDING MANUAL ENTRY",
    "manual_baseline_min_per_resume": "PENDING MANUAL ENTRY",
    "notebooklm_context_notes": "PENDING MANUAL ENTRY",
    "reviewer_notes": "PENDING MANUAL ENTRY",
    "updated_at_utc": "",
}


def load_tool_comparison_manual() -> dict[str, str]:
    """Load persisted manual NotebookLM / stopwatch entries or PENDING MANUAL ENTRY defaults."""
    out = dict(DEFAULT_TOOL_MANUAL)
    if not TOOL_CMP_MANUAL_CSV.exists():
        return out
    df = pd.read_csv(TOOL_CMP_MANUAL_CSV)
    if not df.empty:
        row = df.iloc[-1].to_dict()
        for k in out:
            if k in row and pd.notna(row[k]) and str(row[k]).strip():
                out[k] = str(row[k]).strip()
    return out


def save_tool_comparison_manual(payload: dict[str, str]) -> None:
    """Persist manual NotebookLM comparison form to 05_results/tool_comparison_manual.csv."""
    TOOL_CMP_MANUAL_CSV.parent.mkdir(parents=True, exist_ok=True)
    record = dict(DEFAULT_TOOL_MANUAL)
    for k, v in payload.items():
        if k in record:
            record[k] = str(v).strip() or "PENDING MANUAL ENTRY"
    record["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    pd.DataFrame([record]).to_csv(TOOL_CMP_MANUAL_CSV, index=False)


DEFAULT_RAI_ITEMS: list[dict[str, Any]] = [
    {
        "item_id": "RAI-01",
        "pillar": "Bias",
        "control": "Career-gap isolation enforced (relevant_experience vs employment_continuity)",
        "critical": True,
        "checked": True,
        "evidence": "04_src/validators.py build_scorer_input() strips career_gaps; 0/29 gap pairs >5 pts.",
    },
    {
        "item_id": "RAI-02",
        "pillar": "Bias",
        "control": "Name & gender swap auditing active under ±5 pt Gate 3 limit",
        "critical": True,
        "checked": True,
        "evidence": "05_results/bias_test_table.xlsx; Gate 3 caught C006_swapped (-7 pts) for human review.",
    },
    {
        "item_id": "RAI-03",
        "pillar": "Privacy (DPDP Act 2023)",
        "control": "Pre-LLM deterministic PII anonymisation strips names, emails, phones, gender, photos",
        "critical": True,
        "checked": True,
        "evidence": "anonymise_resume() replaces PII with opaque IDs (C001) prior to Gemini API calls.",
    },
    {
        "item_id": "RAI-04",
        "pillar": "Privacy (DPDP Act 2023)",
        "control": "Synthetic-only prototyping verified (zero real applicant PII in 03_data/)",
        "critical": True,
        "checked": True,
        "evidence": "Faker en_IN + @synthetic.example.com templates across all 116 corpus files.",
    },
    {
        "item_id": "RAI-05",
        "pillar": "Privacy (DPDP Act 2023)",
        "control": "Production zero-retention endpoint & DPDP notice/consent gate configured before real CVs",
        "critical": False,
        "checked": False,
        "evidence": "PENDING GOVERNANCE SIGN-OFF before onboarding real Chennai applicants.",
    },
    {
        "item_id": "RAI-06",
        "pillar": "Copyright & IP",
        "control": "Original synthetic templates used instead of scraped external job boards or CVs",
        "critical": True,
        "checked": True,
        "evidence": "04_src/generate_data.py and original JDs in 03_data/job_descriptions/.",
    },
    {
        "item_id": "RAI-07",
        "pillar": "Transparency",
        "control": "Verbatim evidence_quote grounding verified via Gate 2 (0 ungrounded skills in batch)",
        "critical": True,
        "checked": True,
        "evidence": "Gate 2 deterministic substring check + 07_report/ai_use_disclosure.md.",
    },
    {
        "item_id": "RAI-08",
        "pillar": "Transparency",
        "control": "Complete 36-case human spot-checks and manual NotebookLM comparison filled",
        "critical": False,
        "checked": False,
        "evidence": "PENDING MANUAL VERIFICATION in Validation & Tool Comparison pages.",
    },
    {
        "item_id": "RAI-09",
        "pillar": "Human Oversight",
        "control": "Mandatory Human-in-the-Loop (Shortlist / Hold / Reject) with zero auto-decisions",
        "critical": True,
        "checked": True,
        "evidence": "Enforced across Screening, Compare, and P4 <=120w policy Gate 4.",
    },
    {
        "item_id": "RAI-10",
        "pillar": "Human Oversight",
        "control": "Recruiters briefed on monthly bias_test.py re-audits across 20 roles/month",
        "critical": False,
        "checked": False,
        "evidence": "PENDING OPERATIONAL HANDOVER with CareerCompass Chennai team.",
    },
]


def load_rai_checklist() -> pd.DataFrame:
    """Load interactive Responsible AI checklist from CSV or defaults."""
    if not RAI_CHECKLIST_CSV.exists():
        return pd.DataFrame(DEFAULT_RAI_ITEMS)
    df = pd.read_csv(RAI_CHECKLIST_CSV)
    if df.empty:
        return pd.DataFrame(DEFAULT_RAI_ITEMS)
    df["critical"] = df["critical"].astype(bool)
    df["checked"] = df["checked"].astype(bool)
    return df


def save_rai_checklist(df: pd.DataFrame) -> None:
    """Persist Responsible AI checklist state to 05_results/responsible_ai_checklist.csv."""
    RAI_CHECKLIST_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RAI_CHECKLIST_CSV, index=False)


@st.cache_data(ttl="5m")
def load_eval_summary() -> dict[str, Any]:
    """Load ACTUAL evaluation summary JSON."""
    path = RESULTS_DIR / "evaluation_summary.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def df_to_excel_bytes(sheets: dict[str, pd.DataFrame]) -> bytes:
    """Serialize one or more DataFrames to an in-memory .xlsx byte buffer."""
    from io import BytesIO

    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, index=False, sheet_name=name[:31])
    return buf.getvalue()


def parse_uploaded_resume_bytes(filename: str, data: bytes) -> tuple[str, str | None]:
    """
    Parse an uploaded PDF, DOCX, or TXT resume purely in memory.
    Returns (extracted_text, friendly_error_or_None). Never writes to disk.
    """
    from io import BytesIO

    ext = Path(filename).suffix.lower()
    if not data:
        return "", "The uploaded file is empty. Please upload a fictional PDF, DOCX, or TXT resume."

    if ext == ".txt":
        for enc in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                text = ""
        if not text.strip():
            return "", "No readable text found in this TXT file."
        return text.strip(), None

    if ext == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(data))
            if getattr(reader, "is_encrypted", False):
                return "", "This PDF is password-protected and cannot be read."
            pages_text = [(page.extract_text() or "").strip() for page in reader.pages]
            text = "\n\n".join(p for p in pages_text if p)
        except Exception:
            return "", "Could not parse this PDF file. Please upload a valid text-based PDF, DOCX, or TXT resume."
        if not text.strip():
            return (
                "",
                "No readable text was found in this PDF (it may be a scanned image). "
                "Please upload a text-based PDF, DOCX, or TXT resume.",
            )
        return text.strip(), None

    if ext == ".docx":
        try:
            from docx import Document

            doc = Document(BytesIO(data))
            chunks = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            for tbl in doc.tables:
                for row in tbl.rows:
                    row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                    if row_txt:
                        chunks.append(row_txt)
            text = "\n".join(chunks)
        except Exception:
            return "", "Could not parse this DOCX file. Please upload a valid PDF, DOCX, or TXT resume."
        if not text.strip():
            return "", "No readable text found in this DOCX file."
        return text.strip(), None

    return "", f"Unsupported file format '{ext or 'unknown'}'. Please upload a PDF, DOCX, or TXT file."


def anonymise_uploaded_resume(raw_text: str, candidate_id: str) -> tuple[str, dict[str, Any]]:
    """
    Strip PII (name, email, phone, photo, gender lines) from arbitrary uploaded
    resume text before sending to Gemini, reusing validators.anonymise_resume.
    """
    import re
    from validators import anonymise_resume

    lines = raw_text.splitlines()
    extra_removed: list[str] = []

    # Strip top header line if it looks like a standalone full name without "Name:" prefix
    if lines:
        first = lines[0].strip()
        if (
            first
            and ":" not in first
            and not first.isupper()
            and re.match(r"^(?:Mr\.|Ms\.|Mrs\.|Dr\.)?\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}$", first)
        ):
            lines[0] = f"Name: {first}"

    # Normalise photo / image placeholder lines so anonymise_resume catches them
    norm_lines: list[str] = []
    for ln in lines:
        low = ln.strip().lower()
        if any(tok in low for tok in ("photo:", "headshot:", "portrait:", "[photo", "profile photo")):
            extra_removed.append("photo")
            continue
        norm_lines.append(ln)

    anon_text, meta = anonymise_resume("\n".join(norm_lines), candidate_id)

    # Extra fallback scrubbing for varied 10+ digit phone formats (preserving YYYY-YYYY date ranges)
    anon_text, p_cnt = re.subn(
        r"(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?|\d{3,5}[\s.-])\d{3,5}[\s.-]?\d{3,5}",
        lambda m: (
            m.group(0)
            if re.fullmatch(r"(?:19|20)\d{2}[\s.-](?:19|20)\d{2}", m.group(0).strip())
            else ("[REDACTED_PHONE]" if sum(ch.isdigit() for ch in m.group(0)) >= 10 else m.group(0))
        ),
        anon_text,
    )
    if p_cnt and "inline_phone" not in meta["removed_fields"]:
        extra_removed.append("inline_phone")

    meta["removed_fields"] = sorted(set(meta["removed_fields"] + extra_removed))
    return anon_text, meta
