"""
Ashby ATS Job Board Scanner.
"""

from typing import List, Optional
import aiohttp
from src.scanners.base import BaseScanner, format_company_name
from src.core.models import JobPosting, ATSPlatform


class AshbyScanner(BaseScanner):
    def __init__(self):
        super().__init__(ATSPlatform.ASHBY)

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
        url = f"https://api.ashbyhq.com/posting-api/job-board/{company_slug}"
        postings: List[JobPosting] = []
        timeout = aiohttp.ClientTimeout(total=12, sock_connect=5, sock_read=8)
        try:
            async with session.get(url, timeout=timeout) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
                jobs = data.get("jobs", [])
                for j in jobs:
                    title = j.get("title", "")
                    loc = j.get("location") or ""
                    addr_country = ((j.get("address") or {}).get("postalAddress") or {}).get("addressCountry") or ""
                    if addr_country and addr_country.lower() not in loc.lower():
                        loc = f"{loc}, {addr_country}".strip(", ")

                    secondary_locs: List[str] = []
                    for sl in (j.get("secondaryLocations") or []):
                        if isinstance(sl, dict):
                            sl_loc = (sl.get("location") or "").strip()
                            sl_country = ((sl.get("address") or {}).get("postalAddress") or {}).get("addressCountry") or ""
                            if sl_country and sl_country.lower() not in sl_loc.lower():
                                sl_loc = f"{sl_loc}, {sl_country}".strip(", ")
                            if sl_loc and sl_loc not in secondary_locs:
                                secondary_locs.append(sl_loc)

                    home_lower = [h.lower() for h in (home_terms or []) if h]
                    workplace_type = (j.get("workplaceType") or "").lower()
                    if j.get("isRemote") is False and workplace_type != "remote" and not any(
                        r in loc.lower() for r in ("remote", "worldwide", "global", *home_lower)
                    ):
                        if not work_modes or ("onsite" not in work_modes and "hybrid" not in work_modes):
                            continue

                    if (j.get("isRemote") or workplace_type == "remote") and "remote" not in loc.lower():
                        loc = f"{loc} (Remote)".strip() if loc else "Remote"

                    department_str = " / ".join(
                        p for p in (j.get("department"), j.get("team")) if p and isinstance(p, str)
                    )
                    raw_body = f"{j.get('descriptionPlain') or ''} {j.get('descriptionHtml') or ''}".strip()
                    desc = f"{title} {raw_body}"

                    if (
                        self.matches_keywords(title, role_keywords)
                        and self.matches_industry(title, department=department_str, description=raw_body, industry=industry)
                        and self.matches_location(
                            title,
                            loc,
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
                        if not self.matches_experience(desc, max_years_experience):
                            continue

                        req_years = self.extract_required_years(desc)
                        job_url = j.get("jobUrl") or f"https://jobs.ashbyhq.com/{company_slug}/{j.get('id')}"
                        postings.append(JobPosting(
                            ats=self.platform,
                            company=format_company_name(company_slug),
                            title=title,
                            location=loc,
                            url=job_url,
                            required_years=req_years,
                            work_mode=self.detect_work_mode(title, loc, desc),
                        ))
        except Exception:
            pass
        return postings
