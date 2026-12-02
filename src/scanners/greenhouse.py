"""
Greenhouse ATS Job Board Scanner.
"""

from typing import List, Optional
import aiohttp
from src.scanners.base import BaseScanner, expand_country_terms, format_company_name
from src.core.models import JobPosting, ATSPlatform


class GreenhouseScanner(BaseScanner):
    def __init__(self):
        super().__init__(ATSPlatform.GREENHOUSE)

    async def _check_form_residency_lock(
        self,
        session: aiohttp.ClientSession,
        company_slug: str,
        job_id: object,
        custom_countries: Optional[List[str]] = None,
    ) -> bool:
        """Fetch Greenhouse job questions and return True if mandatory form questions lock residency to US/clearance."""
        if not job_id:
            return False
        q_url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs/{job_id}?questions=true"
        timeout = aiohttp.ClientTimeout(total=6, sock_connect=3, sock_read=4)
        try:
            async with session.get(q_url, timeout=timeout) as resp:
                if resp.status != 200:
                    return False
                detail = await resp.json()
                questions = detail.get("questions") or []
                labels = [
                    str(q.get("label") or "")
                    for q in questions
                    if isinstance(q, dict) and q.get("label")
                ]
                if not labels:
                    return False
                allowed = expand_country_terms(custom_countries) if custom_countries else None
                return self.has_form_residency_restriction(" ".join(labels), allowed_terms=allowed)
        except Exception:
            return False

    async def scan_company(
        self,
        session: aiohttp.ClientSession,
        company_slug: str,
        role_keywords: List[str],
        location_keywords: List[str],
        max_years_experience: Optional[int] = None,
        home_terms: Optional[List[str]] = None,
        geo_scope: Optional[str] = None,
        custom_countries: Optional[List[str]] = None,
        work_modes: Optional[List[str]] = None,
        remote_eligibility: str = "include_unspecified",
        industry: str = "software_it",
    ) -> List[JobPosting]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs?content=true"
        postings: List[JobPosting] = []
        timeout = aiohttp.ClientTimeout(total=12, sock_connect=5, sock_read=8)
        try:
            async with session.get(url, timeout=timeout) as resp:
                if resp.status in (406, 429):
                    raise aiohttp.ClientResponseError(
                        resp.request_info,
                        resp.history,
                        status=resp.status,
                        message=f"Rate limit / WAF block (HTTP {resp.status})",
                    )
                if resp.status != 200:
                    return []
                data = await resp.json()
                jobs = data.get("jobs", [])
                for j in jobs:
                    title = j.get("title", "")
                    loc_obj = j.get("location", {})
                    loc_name = loc_obj.get("name") if isinstance(loc_obj, dict) else str(loc_obj) or ""

                    departments = [
                        d.get("name", "")
                        for d in (j.get("departments") or [])
                        if isinstance(d, dict) and d.get("name")
                    ]
                    department_str = " / ".join(departments)

                    secondary_locs: List[str] = []
                    for office in (j.get("offices") or []):
                        if isinstance(office, dict):
                            for key in ("name", "location"):
                                val = (office.get(key) or "").strip()
                                if val and val.lower() != loc_name.lower() and val not in secondary_locs:
                                    secondary_locs.append(val)

                    raw_body = j.get("content") or ""
                    desc_text = f"{title} {raw_body}"
                    if (
                        self.matches_keywords(title, role_keywords)
                        and self.matches_industry(title, department=department_str, description=raw_body, industry=industry)
                        and self.matches_location(
                            title,
                            loc_name,
                            location_keywords,
                            description=raw_body,
                            home_terms=home_terms,
                            geo_scope=geo_scope,
                            custom_countries=custom_countries,
                            work_modes=work_modes,
                            remote_eligibility=remote_eligibility,
                            secondary_locations=secondary_locs,
                        )
                    ):
                        if not self.matches_experience(desc_text, max_years_experience):
                            continue

                        job_id = j.get("id")
                        if (geo_scope or "").lower() != "any" and not (
                            location_keywords and any(k.lower() in ("all", "any", "*") for k in location_keywords)
                        ):
                            if await self._check_form_residency_lock(
                                session, company_slug, job_id, custom_countries=custom_countries
                            ):
                                continue

                        req_years = self.extract_required_years(desc_text)
                        abs_url = j.get("absolute_url") or ""
                        if "greenhouse.io" in abs_url:
                            job_url = abs_url
                        elif job_id:
                            job_url = f"https://job-boards.greenhouse.io/{company_slug}/jobs/{job_id}"
                        else:
                            job_url = abs_url

                        postings.append(JobPosting(
                            ats=self.platform,
                            company=format_company_name(company_slug),
                            title=title,
                            location=loc_name,
                            url=job_url,
                            required_years=req_years,
                            work_mode=self.detect_work_mode(title, loc_name, desc_text),
                        ))
        except aiohttp.ClientResponseError as e:
            if e.status in (406, 429):
                raise
        except Exception:
            pass
        return postings
