"""Modular Job Provider Adapters & Normalization Service.
- Supports authorized LinkedIn Talent Partner API when configured (never scrapes or fabricates).
- Supports legitimate open public job APIs: Remotive and Arbeitnow.
- Strictly validates HTTP/HTTPS application URLs to prevent XSS/open-redirect/malformed injection.
"""

import html
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.services.seed_catalog import SKILLS_CATALOG

SKILL_EXTRACTION_RULES = [
    ("Python", [r"\bpython\b"]),
    ("JavaScript", [r"\bjavascript\b", r"\bjs\b"]),
    ("TypeScript", [r"\btypescript\b", r"\bts\b"]),
    ("Java", [r"\bjava\b"]),
    ("C++", [r"\bc\+\+\b", r"\bcpp\b"]),
    ("HTML & CSS", [r"\bhtml\b", r"\bcss\b"]),
    ("React", [r"\breact(?:\.js|js)?\b"]),
    ("Tailwind CSS", [r"\btailwind\b"]),
    ("FastAPI", [r"\bfastapi\b"]),
    ("Node.js", [r"\bnode\.?js\b", r"\bexpress\b"]),
    ("REST APIs", [r"\brest\s*api\b", r"\bapis?\b", r"\bgraphql\b"]),
    ("SQL", [r"\bsql\b", r"\bmysql\b", r"\bsqlite\b"]),
    ("PostgreSQL", [r"\bpostgres(?:ql)?\b"]),
    ("Git & GitHub", [r"\bgit\b", r"\bgithub\b"]),
    ("Docker", [r"\bdocker\b", r"\bkubernetes\b"]),
    ("Data Structures & Algorithms", [r"\balgorithms?\b", r"\bdata structures?\b"]),
    ("Object-Oriented Programming", [r"\boop\b", r"\bobject[- ]oriented\b"]),
    ("Machine Learning", [r"\bmachine learning\b", r"\bllm\b", r"\bai\b", r"\bpandas\b", r"\bscikit\b"]),
    ("Problem Solving & Communication", [r"\bcommunication\b", r"\bcollaboration\b", r"\banalysis\b"]),
]

ROLE_CATEGORY_KEYWORDS = [
    ("AI Engineer", ["ai engineer", "llm", "generative ai", "prompt engineer", "ai developer"]),
    ("Machine Learning Engineer", ["machine learning", "ml engineer", "deep learning", "nlp", "computer vision"]),
    ("Data Analyst", ["data analyst", "analytics", "business intelligence", "bi analyst", "data analytics"]),
    ("Full Stack Developer", ["full stack", "full-stack", "fullstack"]),
    ("Frontend Developer", ["frontend", "front-end", "front end", "react developer", "ui engineer"]),
    ("Backend Developer", ["backend", "back-end", "back end", "api developer", "server engineer"]),
    ("Python Developer", ["python developer", "python engineer", "django", "fastapi"]),
    ("Software Developer", ["software engineer", "software developer", "junior developer", "intern"]),
]


def validate_safe_http_url(raw_url: Optional[str]) -> str:
    """Strictly validates that a URL is an absolute http:// or https:// URL without unsafe schemes."""
    if not raw_url or not isinstance(raw_url, str):
        return ""
    candidate = raw_url.strip()
    if not candidate or len(candidate) > 1500:
        return ""
    if any(ch in candidate for ch in ["\r", "\n", "\t", " "]):
        return ""
    low = candidate.lower()
    if low.startswith(("javascript:", "data:", "vbscript:", "file:", "//")):
        return ""
    try:
        parsed = urlparse(candidate)
    except Exception:
        return ""
    if parsed.scheme.lower() not in ("http", "https"):
        return ""
    if not parsed.netloc or "." not in parsed.netloc:
        return ""
    return candidate


def strip_html_to_text(raw_html: Optional[str], max_len: int = 900) -> str:
    if not raw_html:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw_html)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        return text[: max_len - 3].rstrip() + "..."
    return text


def extract_skills_from_text(title: str, description: str, tags: List[str]) -> List[str]:
    haystack = f"{title} {description} {' '.join(tags)}".lower()
    found = []
    for skill_name, patterns in SKILL_EXTRACTION_RULES:
        if any(re.search(pat, haystack) for pat in patterns):
            found.append(skill_name)
    # Preserve genuine provider tech tags if matching our catalog or clean short tags
    catalog_lower = {s["name"].lower(): s["name"] for s in SKILLS_CATALOG}
    for t in tags:
        clean = str(t).strip()
        if clean.lower() in catalog_lower and catalog_lower[clean.lower()] not in found:
            found.append(catalog_lower[clean.lower()])
    return found[:8]


def infer_role_category(title: str, description: str, tags: List[str]) -> str:
    hay = f"{title} {' '.join(tags)} {description[:300]}".lower()
    for role_title, keywords in ROLE_CATEGORY_KEYWORDS:
        if any(kw in hay for kw in keywords):
            return role_title
    return "Software Developer"


def normalize_employment_type(raw_type: Optional[str], title: str = "") -> str:
    combined = f"{raw_type or ''} {title}".lower()
    if "intern" in combined or "apprentice" in combined:
        return "Internship"
    if "part_time" in combined or "part-time" in combined or "part time" in combined:
        return "Part-Time"
    if "contract" in combined or "freelance" in combined:
        return "Contract"
    return "Full-Time"


def normalize_work_mode(is_remote: Optional[bool], location: str, title: str = "") -> str:
    hay = f"{location} {title}".lower()
    if "hybrid" in hay:
        return "Hybrid"
    if is_remote is True or "remote" in hay or "anywhere" in hay or "worldwide" in hay:
        return "Remote"
    if location and location.strip().lower() not in ("", "not provided", "n/a"):
        return "Onsite"
    return "Not specified"


def infer_experience_level(title: str, description: str, explicit_level: Optional[str] = None) -> str:
    if explicit_level and explicit_level.strip():
        return explicit_level.strip()
    hay = f"{title} {description[:250]}".lower()
    if any(k in hay for k in ["intern", "internship", "trainee", "apprentice"]):
        return "Internship / Student"
    if any(k in hay for k in ["junior", "entry level", "entry-level", "graduate", "fresher"]):
        return "Entry-Level / Junior"
    if any(k in hay for k in ["senior", "staff", "principal", "lead"]):
        return "Senior"
    if any(k in hay for k in ["mid-level", "mid level", "intermediate"]):
        return "Mid-Level"
    return "Not provided"


class BaseJobProvider:
    name: str = "Unknown"
    source_url: str = ""

    def is_configured(self) -> bool:
        return True

    def status_info(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "configured": self.is_configured(),
            "source_url": self.source_url,
        }

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raise NotImplementedError


class LinkedInAuthorizedProvider(BaseJobProvider):
    """Adapter for official authorized LinkedIn Talent Partner API.
    Strictly disabled unless LINKEDIN_ACCESS_TOKEN and LINKEDIN_PARTNER_API_URL are provided.
    Never scrapes LinkedIn or fabricates LinkedIn vacancies.
    """

    name = "LinkedIn (Authorized)"
    source_url = "https://www.linkedin.com/jobs/"

    def is_configured(self) -> bool:
        return settings.is_linkedin_configured

    def status_info(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "configured": self.is_configured(),
            "source_url": self.source_url,
            "note": (
                "Authorized LinkedIn Partner API configured."
                if self.is_configured()
                else "Not configured — requires official LinkedIn Talent Solutions partner credentials (LINKEDIN_ACCESS_TOKEN & LINKEDIN_PARTNER_API_URL)."
            ),
        }

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        if not self.is_configured():
            return []
        headers = {
            "Authorization": f"Bearer {settings.LINKEDIN_ACCESS_TOKEN}",
            "X-Restli-Protocol-Version": "2.0.0",
            "Accept": "application/json",
        }
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(settings.LINKEDIN_PARTNER_API_URL, headers=headers)
            resp.raise_for_status()
            payload = resp.json()

        raw_items = payload.get("elements") or payload.get("jobs") or []
        normalized = []
        for item in raw_items:
            app_url = validate_safe_http_url(item.get("applyUrl") or item.get("url"))
            if not app_url:
                continue
            title = str(item.get("title") or "").strip()
            company = str(item.get("companyName") or item.get("company") or "").strip()
            if not title or not company:
                continue
            loc = str(item.get("location") or "Not provided").strip()
            desc = strip_html_to_text(item.get("description", ""))
            emp_type = normalize_employment_type(item.get("employmentType"), title)
            work_mode = normalize_work_mode(item.get("remote"), loc, title)
            skills = extract_skills_from_text(title, desc, item.get("skills") or [])
            normalized.append(
                {
                    "provider_name": self.name,
                    "provider_job_id": str(item.get("id") or item.get("jobId") or app_url),
                    "title": title,
                    "company": company,
                    "company_logo_url": validate_safe_http_url(item.get("companyLogoUrl")),
                    "location": loc,
                    "work_mode": work_mode,
                    "employment_type": emp_type,
                    "opportunity_type": emp_type,
                    "role_category": infer_role_category(title, desc, skills),
                    "experience_level": infer_experience_level(title, desc, item.get("experienceLevel")),
                    "description": desc or "Refer to the original LinkedIn posting for full details.",
                    "required_skills": skills,
                    "eligibility": "See original LinkedIn posting for eligibility and requirements.",
                    "posting_date": str(item.get("listedAt") or "")[:10],
                    "application_deadline": str(item.get("expireAt") or "")[:10],
                    "expiry_date": str(item.get("expireAt") or "")[:10],
                    "application_url": app_url,
                    "source_url": self.source_url,
                    "source_label": "LinkedIn (Authorized API)",
                    "job_status": "Active",
                }
            )
        return normalized


class RemotiveProvider(BaseJobProvider):
    """Public Remotive Remote Jobs API (https://remotive.com/api/remote-jobs).
    Open access without API key; attributes Remotive and preserves original Remotive job URLs.
    """

    name = "Remotive"
    source_url = "https://remotive.com/remote-jobs"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(settings.REMOTIVE_API_URL, headers={"User-Agent": "SkillBridge/1.0"})
            resp.raise_for_status()
            payload = resp.json()

        jobs = payload.get("jobs") or []
        normalized = []
        for item in jobs[:50]:
            app_url = validate_safe_http_url(item.get("url"))
            title = str(item.get("title") or "").strip()
            company = str(item.get("company_name") or "").strip()
            if not app_url or not title or not company:
                continue

            loc = str(item.get("candidate_required_location") or "Remote").strip() or "Remote"
            desc = strip_html_to_text(item.get("description", ""))
            tags = [str(t) for t in (item.get("tags") or [])]
            if item.get("category"):
                tags.append(str(item["category"]))
            emp_type = normalize_employment_type(item.get("job_type"), title)
            skills = extract_skills_from_text(title, desc, tags)
            pub_date = str(item.get("publication_date") or "")[:10]

            normalized.append(
                {
                    "provider_name": self.name,
                    "provider_job_id": str(item.get("id")),
                    "title": title,
                    "company": company,
                    "company_logo_url": validate_safe_http_url(item.get("company_logo")),
                    "location": loc,
                    "work_mode": "Remote",
                    "employment_type": emp_type,
                    "opportunity_type": emp_type,
                    "role_category": infer_role_category(title, desc, tags),
                    "experience_level": infer_experience_level(title, desc),
                    "description": desc or "See the original Remotive listing for full job responsibilities.",
                    "required_skills": skills,
                    "eligibility": f"Location requirement: {loc}. See original posting for full eligibility.",
                    "posting_date": pub_date,
                    "application_deadline": "",
                    "expiry_date": "",
                    "application_url": app_url,
                    "source_url": self.source_url,
                    "source_label": "Remotive Public Jobs API",
                    "job_status": "Active",
                }
            )
        return normalized


class ArbeitnowProvider(BaseJobProvider):
    """Public Arbeitnow Job Board API (https://www.arbeitnow.com/api/job-board-api).
    Open access without API key; preserves original Arbeitnow application links.
    """

    name = "Arbeitnow"
    source_url = "https://www.arbeitnow.com/jobs"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(settings.ARBEITNOW_API_URL, headers={"User-Agent": "SkillBridge/1.0"})
            resp.raise_for_status()
            payload = resp.json()

        jobs = payload.get("data") or []
        normalized = []
        for item in jobs[:50]:
            app_url = validate_safe_http_url(item.get("url"))
            title = str(item.get("title") or "").strip()
            company = str(item.get("company_name") or "").strip()
            if not app_url or not title or not company:
                continue

            loc = str(item.get("location") or ("Remote" if item.get("remote") else "Not provided")).strip()
            desc = strip_html_to_text(item.get("description", ""))
            tags = [str(t) for t in (item.get("tags") or [])]
            job_types = item.get("job_types") or []
            raw_type = " ".join(str(t) for t in job_types) if isinstance(job_types, list) else str(job_types)
            emp_type = normalize_employment_type(raw_type, title)
            work_mode = normalize_work_mode(bool(item.get("remote")), loc, title)
            skills = extract_skills_from_text(title, desc, tags)

            pub_date = ""
            created_ts = item.get("created_at")
            if isinstance(created_ts, (int, float)) and created_ts > 0:
                pub_date = datetime.fromtimestamp(created_ts, tz=timezone.utc).strftime("%Y-%m-%d")

            normalized.append(
                {
                    "provider_name": self.name,
                    "provider_job_id": str(item.get("slug") or app_url),
                    "title": title,
                    "company": company,
                    "company_logo_url": "",
                    "location": loc,
                    "work_mode": work_mode,
                    "employment_type": emp_type,
                    "opportunity_type": emp_type,
                    "role_category": infer_role_category(title, desc, tags),
                    "experience_level": infer_experience_level(title, desc),
                    "description": desc or "See the original Arbeitnow listing for full details.",
                    "required_skills": skills,
                    "eligibility": f"Work mode: {work_mode}. Location: {loc}.",
                    "posting_date": pub_date,
                    "application_deadline": "",
                    "expiry_date": "",
                    "application_url": app_url,
                    "source_url": self.source_url,
                    "source_label": "Arbeitnow Public Job Board API",
                    "job_status": "Active",
                }
            )
        return normalized


def get_registered_providers() -> List[BaseJobProvider]:
    return [
        LinkedInAuthorizedProvider(),
        RemotiveProvider(),
        ArbeitnowProvider(),
    ]
