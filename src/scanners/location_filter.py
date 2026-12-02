"""
Location, residency eligibility, role keyword, industry, and experience filtering for job scanners.
"""

import re
import unicodedata
from typing import List, Optional, Set

from src.scanners.constants import (
    AMERICAS_RE,
    APAC_KEYS,
    CENTRAL_CARIBBEAN_LATAM_KEYS,
    COUNTRY_SYNONYMS,
    CROSS_BORDER_GLOBAL_RE,
    EMEA_ONLY_KEYS,
    EUROPE_KEYS,
    EXPERIENCE_PATTERNS,
    FORM_RESIDENCY_RESTRICTION_RE,
    GLOBAL_REMOTE_RE,
    HYBRID_RE,
    IT_BODY_SIGNAL_PATTERNS,
    IT_DEPARTMENT_RE,
    LATAM_OR_GLOBAL_RE,
    LATAM_RE,
    LATAM_REGION_RE,
    LATAM_SINGLE_COUNTRIES_RE,
    NON_IT_BODY_RE,
    NON_IT_TITLE_OR_DEPT_RE,
    NORTH_AMERICA_KEYS,
    NORTH_AMERICA_ONLY_RE,
    NORTH_AMERICA_RE,
    ONSITE_RE,
    OPTIONAL_ROLE_MODIFIERS,
    OTHER_REGIONS_RESTRICTED_RE,
    REGION_PATTERNS,
    REMOTE_FILLER_RE,
    RESIDENCY_RESTRICTION_RE,
    RESTRICTED_LOCATION_RE,
    ROLE_ACRONYM_MAP,
    SOUTH_AMERICA_KEYS,
    UNAMBIGUOUS_IT_TITLE_RE,
)


def _strip_accents(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("utf-8")


def _strip_html(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def expand_country_terms(countries: Optional[List[str]]) -> List[str]:
    """Expands country names or ISO codes into bilingual search terms."""
    if not countries:
        return []
    result: Set[str] = set()
    for c in countries:
        if not c or not c.strip():
            continue
        cleaned = c.strip().lower()
        unaccented = _strip_accents(cleaned)
        if cleaned in COUNTRY_SYNONYMS:
            result.update(COUNTRY_SYNONYMS[cleaned])
        elif unaccented in COUNTRY_SYNONYMS:
            result.update(COUNTRY_SYNONYMS[unaccented])
        else:
            result.add(cleaned)
        # Keep non-2-letter raw country name too (avoid ambiguous 2-letter codes like 'co', 'ar', 'de', 'pa')
        if len(cleaned) > 2:
            result.add(cleaned)
    return list(result)


def resolve_country_regions(countries: Optional[List[str]]) -> Set[str]:
    """
    Resolve upward enclosing regions for selected residence countries.
    Example: Uruguay -> {'latam', 'south_america', 'americas'}.
    """
    regions: Set[str] = set()
    if not countries:
        return regions

    expanded = expand_country_terms(countries)
    candidates = set(expanded)
    for c in countries:
        if c and c.strip():
            cl = c.strip().lower()
            candidates.add(cl)
            candidates.add(_strip_accents(cl))

    for term in candidates:
        norm = _strip_accents(term.lower())
        if term in SOUTH_AMERICA_KEYS or norm in SOUTH_AMERICA_KEYS:
            regions.update({"latam", "south_america", "americas"})
        if term in CENTRAL_CARIBBEAN_LATAM_KEYS or norm in CENTRAL_CARIBBEAN_LATAM_KEYS:
            regions.update({"latam", "americas"})
        if term in NORTH_AMERICA_KEYS or norm in NORTH_AMERICA_KEYS:
            regions.update({"north_america", "americas"})
        if term in EUROPE_KEYS or norm in EUROPE_KEYS:
            regions.update({"europe", "emea"})
        if term in APAC_KEYS or norm in APAC_KEYS:
            regions.add("apac")
        if term in EMEA_ONLY_KEYS or norm in EMEA_ONLY_KEYS:
            regions.add("emea")

    return regions


def build_home_region_re(home_terms: Optional[List[str]] = None) -> re.Pattern:
    """Regex matching candidate's region: LATAM terms plus candidate city/country from profile."""
    terms = ["latam", r"latin\s+america", r"latinoam[eé]rica", r"south\s+america", r"sudam[eé]rica"]
    for t in home_terms or []:
        t = (t or "").strip()
        if t:
            escaped = re.escape(t.lower()).replace(r"\ ", r"\s+")
            if escaped not in terms:
                terms.append(escaped)
    return re.compile(r"\b(" + "|".join(terms) + r")\b", re.IGNORECASE)


def build_home_only_re(home_terms: Optional[List[str]] = None) -> re.Pattern:
    """Regex matching only the candidate's own city/country declared in profile."""
    terms = [re.escape((t or "").strip().lower()).replace(r"\ ", r"\s+") for t in (home_terms or []) if (t or "").strip()]
    if not terms:
        return re.compile(r"(?!x)x")
    return re.compile(r"\b(" + "|".join(terms) + r")\b", re.IGNORECASE)


def build_terms_re(terms: Optional[List[str]]) -> Optional[re.Pattern]:
    """Build a whole-word alternation regex for a list of location terms."""
    cleaned = [re.escape((t or "").strip().lower()).replace(r"\ ", r"\s+") for t in (terms or []) if (t or "").strip()]
    if not cleaned:
        return None
    return re.compile(r"(?<!\w)(?:" + "|".join(cleaned) + r")(?!\w)", re.IGNORECASE)


def format_company_name(name: str) -> str:
    """Format company slug or raw name so each word starts with a capital letter."""
    if not name:
        return ""
    return re.sub(r"(^|[\s\-_]+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), name)


def _split_location_segments(loc_str: str) -> List[str]:
    """Split multi-location strings (e.g. 'Remote (US & LATAM)', 'FL - Remote; IN - Remote') into segments."""
    if not loc_str or not loc_str.strip():
        return []
    raw_parts = re.split(r"[;|/]+|\s+&\s+|\s+\band\b\s+|\s+\bor\b\s+", loc_str)
    segments = [p.strip(" ()[]-–,") for p in raw_parts if p and p.strip(" ()[]-–,")]
    return segments or [loc_str.strip()]


def _strip_remote_filler(text: str) -> str:
    """Remove remote/work-mode filler words and punctuation to see if a specific place remains."""
    if not text:
        return ""
    stripped = REMOTE_FILLER_RE.sub(" ", text)
    stripped = re.sub(r"[^a-zA-Z0-9\u00C0-\u024F]+", " ", stripped).strip()
    return stripped


def is_unspecified_remote_location(loc_str: str) -> bool:
    """
    Return True when an ATS location string says only Remote / Fully Remote / WFH
    with no country, state, city, or region attached.
    """
    if not loc_str or not loc_str.strip():
        return False
    has_remote = bool(
        re.search(r"\b(remote|remoto|remota|work\s+from\s+home|wfh|telecommute|virtual|distributed)\b", loc_str, re.IGNORECASE)
    )
    if not has_remote:
        return False
    if GLOBAL_REMOTE_RE.search(loc_str):
        return False
    if re.search(r"\banywhere\b", loc_str, re.IGNORECASE) and not _strip_remote_filler(loc_str):
        return False
    return _strip_remote_filler(loc_str) == ""


def is_global_remote_location(loc_str: str) -> bool:
    """
    Return True when an ATS location string explicitly marks a global/worldwide remote position.
    Never matches 'Anywhere in the US' or similar country-restricted phrases.
    """
    if not loc_str or not loc_str.strip():
        return False
    for seg in _split_location_segments(loc_str):
        if GLOBAL_REMOTE_RE.search(seg):
            # Reject contradictory phrases like "Global - US only"
            if re.search(r"\b(us|usa|u\.s\.|united\s+states|canada|uk|eu)\s+only\b", seg, re.IGNORECASE):
                continue
            return True
        if re.search(r"\banywhere\b", seg, re.IGNORECASE):
            if _strip_remote_filler(seg) == "":
                return True
    return False


def _segment_matches_region(segment: str, region_key: str) -> bool:
    """Check whether a single ATS location segment matches an enclosing region."""
    if not segment:
        return False
    if region_key == "americas":
        return bool(AMERICAS_RE.search(segment) and not NORTH_AMERICA_ONLY_RE.search(segment))
    pattern = REGION_PATTERNS.get(region_key)
    return bool(pattern and pattern.search(segment))


def _matches_hiring_in_terms(text: str, target_patterns: List[str]) -> bool:
    """
    Return True if the job description explicitly mentions hiring or accepting remote
    candidates in any of target_patterns (avoids matching marketing blurbs like 'customers in LATAM').
    """
    if not text or not target_patterns:
        return False
    clean = _strip_html(text)
    target_alt = "|".join(target_patterns)
    hiring_re = re.compile(
        r"(?:"
        r"(?:open\s+to|hiring|recruiting|looking\s+for|available\s+to|accepting|welcome|seeking)\s+"
        r"(?:remote\s+)?(?:candidates?|applicants?|engineers?|developers?|talent|contractors?|employees?|team\s+members?|people|folks)?\s*"
        r"(?:who\s+)?(?:are\s+)?(?:based\s+|located\s+|residing\s+|living\s+|working\s+)?(?:in|from|across|throughout|within)\s+"
        r"(?:[^.\n;]{0,60}?\b)?(?:" + target_alt + r")\b"
        r"|"
        r"(?:remote\s+(?:from|across|in|within)|work(?:ing)?\s+(?:remotely\s+)?from|based\s+in|located\s+in|residing\s+in)\s+"
        r"(?:[^.\n;]{0,40}?\b)?(?:" + target_alt + r")\b"
        r")",
        re.IGNORECASE,
    )
    return bool(hiring_re.search(clean))


def _build_phrase_regex(phrase: str) -> re.Pattern:
    """Build a strict word-boundary regex for a single word or multi-word role phrase."""
    tokens = [w for w in re.split(r"[\s/_\-]+", phrase.strip().lower()) if w]
    if not tokens:
        return re.compile(r"(?!x)x")
    escaped = [re.escape(tok) for tok in tokens]
    # Allow trailing plural 's' on alphabetic words >= 4 chars (e.g. Tester/Testers, Engineer/Engineers)
    if len(tokens[-1]) >= 4 and not tokens[-1].endswith("s") and tokens[-1].isalpha():
        escaped[-1] = escaped[-1] + r"s?"
    return re.compile(r"(?<!\w)" + r"[\s/_\-]+".join(escaped) + r"(?!\w)", re.IGNORECASE)


def _word_boundary_match(token: str, text: str) -> bool:
    """Whole-word match safe for tokens containing symbols like C#, C++, Node.js."""
    esc = re.escape(token)
    if len(token) >= 4 and not token.endswith("s") and token.isalpha():
        esc = esc + r"s?"
    return bool(re.search(r"(?<!\w)" + esc + r"(?!\w)", text, re.IGNORECASE))


class ScannerFilterMixin:
    """Provides filtering and qualification methods for ATS job postings."""

    def matches_keywords(self, title: str, keywords: List[str]) -> bool:
        """
        Check if job title matches target keywords using whole-word boundaries,
        exact phrase matching, and controlled acronym expansions.
        Never matches partial substrings inside unrelated words (e.g. 'Test' inside 'Testosterone').
        """
        if not keywords:
            return True
        t_str = (title or "").strip()
        if not t_str:
            return False

        for k in keywords:
            k_clean = (k or "").strip()
            if not k_clean:
                continue
            k_lower = k_clean.lower()

            # 1. Exact acronym or role-phrase expansion registered in ROLE_ACRONYM_MAP
            if k_lower in ROLE_ACRONYM_MAP:
                if ROLE_ACRONYM_MAP[k_lower].search(t_str):
                    return True
                # Also allow exact phrase match with word boundaries
                if _build_phrase_regex(k_lower).search(t_str):
                    return True
                continue

            # 2. Exact phrase match with word boundaries
            if _build_phrase_regex(k_lower).search(t_str):
                return True

            # 3. Multi-word custom phrases: require ALL core tokens to match as whole words
            k_words = [w for w in re.split(r"[\s/_\-]+", k_lower) if w]
            if len(k_words) == 1:
                if _word_boundary_match(k_words[0], t_str):
                    return True
            elif len(k_words) > 1:
                core_words = [w for w in k_words if w not in OPTIONAL_ROLE_MODIFIERS]
                required_words = core_words if len(core_words) >= 2 else k_words
                if all(_word_boundary_match(w, t_str) for w in required_words):
                    return True

        return False

    def matches_industry(
        self,
        title: str,
        department: str = "",
        description: str = "",
        industry: Optional[str] = "software_it",
    ) -> bool:
        """
        Validate that a job posting belongs to the selected industry/area.
        When industry == 'software_it':
          - Discards explicit non-IT domains (construction/civil, food/plant, clinical/pharma, PLC/industrial, call center).
          - Unambiguous software titles pass directly unless explicitly excluded by a non-IT domain.
          - Ambiguous titles (QA, QC, QE, QIA, Quality Engineer, Test Engineer, Automation Engineer)
            require tech department or software vocabulary when a description is present.
          - If the ATS omits the description, only discards when title or department names a non-IT industry.
        When industry is 'all' or empty, returns True.
        """
        ind = (industry or "all").strip().lower()
        if ind in ("all", "any", "none", ""):
            return True
        if ind != "software_it":
            return True

        t_str = (title or "").strip()
        dept_str = (department or "").strip()
        clean_desc = _strip_html(description or "")

        is_unambiguous_it_title = bool(UNAMBIGUOUS_IT_TITLE_RE.search(t_str))
        title_is_non_it = bool(NON_IT_TITLE_OR_DEPT_RE.search(t_str))
        dept_is_non_it = bool(NON_IT_TITLE_OR_DEPT_RE.search(dept_str))

        # 1. Explicit non-IT role in title always rejects unless title explicitly says software/SDET/etc.
        if title_is_non_it and not is_unambiguous_it_title:
            return False

        # 2. Explicit non-IT department rejects ambiguous titles (and even unambiguous ones if title has no software keyword)
        if dept_is_non_it and not is_unambiguous_it_title:
            return False

        # Count distinct positive software/IT signal groups in description
        it_signal_count = 0
        if clean_desc:
            for _, pat in IT_BODY_SIGNAL_PATTERNS:
                if pat.search(clean_desc):
                    it_signal_count += 1

        has_non_it_body = bool(clean_desc and NON_IT_BODY_RE.search(clean_desc))

        # 3. Unambiguous software titles (e.g. SDET, QA Automation, Software Tester, Software QA Engineer)
        if is_unambiguous_it_title:
            # Guard against industrial/clinical roles only if body is strongly non-IT with almost no software terms
            if has_non_it_body and it_signal_count < 2 and not re.search(r"\b(software|sdet|web|mobile|playwright|selenium|cypress)\b", t_str, re.IGNORECASE):
                return False
            return True

        # 4. Ambiguous titles (QA, QC, QE, QIA, Quality Engineer, Test Engineer, Automation Engineer, etc.)
        # If ATS returned no meaningful body, keep the posting as long as title/department were not non-IT
        if len(clean_desc) < 40:
            return True

        # Strong non-IT indicators in body discard unless posting clearly describes a software role (>= 3 IT signals)
        if has_non_it_body and it_signal_count < 3:
            return False

        dept_is_it = bool(dept_str and IT_DEPARTMENT_RE.search(dept_str))
        if dept_is_it and it_signal_count >= 1:
            return True

        if it_signal_count >= 2:
            return True

        # Single strong unambiguous software/QA tool signal is enough when there are no non-IT body indicators
        if not has_non_it_body and it_signal_count == 1:
            strong_single = any(
                pat.search(clean_desc)
                for key, pat in IT_BODY_SIGNAL_PATTERNS
                if key in ("software", "qa_tools", "cicd_git", "stack_arch", "saas", "sdet_qa", "qa_process", "api")
            )
            if strong_single:
                return True

        return False

    def detect_work_mode(self, title: str, location: str, description: str = "") -> str:
        """
        Detect whether a vacancy is remote, hybrid, or onsite based on title and location.
        Returns 'hybrid', 'onsite', or 'remote'.
        """
        t_str = (title or "").strip()
        loc_str = (location or "").strip()
        combined = f"{t_str} {loc_str}".strip()

        if HYBRID_RE.search(t_str) or HYBRID_RE.search(loc_str):
            return "hybrid"

        has_remote = bool(
            re.search(r"\b(remote|remoto|remota|work\s+from\s+home|wfh|telecommute)\b", combined, re.IGNORECASE)
            or is_global_remote_location(loc_str)
        )
        is_explicit_onsite = bool(ONSITE_RE.search(t_str) or ONSITE_RE.search(loc_str))

        if is_explicit_onsite or (bool(loc_str) and not has_remote):
            return "onsite"

        return "remote"

    def _matches_remote_eligibility(
        self,
        title: str,
        all_locations: List[str],
        description: str,
        direct_re: Optional[re.Pattern],
        inherited_regions: Set[str],
        remote_eligibility: str,
        residency_allowed_terms: Optional[List[str]] = None,
        residency_allowed_regions: Optional[Set[str]] = None,
        is_any_scope: bool = False,
    ) -> bool:
        """
        Core strict eligibility resolver for remote positions:
          1. Rejects hard residency/work-authorization locks in description unless explicitly open to candidate.
          2. Accepts explicit ATS location matches (direct country, inherited region, or global/worldwide).
          3. Handles unspecified 'Remote' locations according to remote_eligibility ('include_unspecified' vs 'strict').
          4. Rejects specific foreign/non-matching ATS locations by default unless description explicitly states
             cross-border or target-region hiring without residency restrictions.
        """
        elig_mode = (remote_eligibility or "include_unspecified").strip().lower()
        t_str = (title or "").strip()
        desc_str = (description or "").strip()

        # 1. Hard residency restriction check in description
        if not is_any_scope and self.has_residency_restriction(
            desc_str,
            allowed_terms=residency_allowed_terms,
            allowed_regions=residency_allowed_regions,
        ):
            return False

        non_empty_locs = [loc.strip() for loc in all_locations if loc and loc.strip()]

        # 2. Check explicit eligibility across ATS primary + secondary locations
        for loc in non_empty_locs:
            if is_global_remote_location(loc):
                return True
            for seg in _split_location_segments(loc):
                if direct_re and direct_re.search(seg):
                    return True
                if any(_segment_matches_region(seg, rk) for rk in inherited_regions):
                    return True
                if is_global_remote_location(seg):
                    return True

        # 2b. Check explicit remote-region marker in title (e.g. "Senior QA Automation Engineer | Remote LATAM Only")
        # Only matches region paired directly with 'remote' to avoid territory titles like "Customer Success Manager, LATAM"
        # or product names like "Hélix Conta Global".
        if t_str:
            title_remote_region_terms = [r"worldwide", r"global"]
            if "latam" in inherited_regions:
                title_remote_region_terms.extend([r"latam", r"latin\s+america"])
            if "south_america" in inherited_regions:
                title_remote_region_terms.append(r"south\s+america")
            if "north_america" in inherited_regions:
                title_remote_region_terms.append(r"north\s+america")
            if "europe" in inherited_regions:
                title_remote_region_terms.extend([r"europe", r"eu"])
            if "emea" in inherited_regions:
                title_remote_region_terms.append(r"emea")
            if "apac" in inherited_regions:
                title_remote_region_terms.append(r"apac")
            if residency_allowed_terms:
                title_remote_region_terms.extend(
                    re.escape(term.lower()).replace(r"\ ", r"\s+")
                    for term in residency_allowed_terms
                    if term and len(term.strip()) > 2
                )
            tr_alt = "|".join(dict.fromkeys(title_remote_region_terms))
            title_remote_re = re.compile(
                rf"\b(?:remote|remoto)\s*[-–,/|(\s]*\s*(?:{tr_alt})\b|"
                rf"\b(?:{tr_alt})\s*[-–,/|)\s]*\s*(?:remote|remoto)\b",
                re.IGNORECASE,
            )
            if title_remote_re.search(t_str):
                return True

        # Build target hiring phrases for description cross-border verification
        hiring_targets: List[str] = []
        if residency_allowed_terms:
            hiring_targets.extend(
                re.escape(t.lower()).replace(r"\ ", r"\s+")
                for t in residency_allowed_terms
                if t and len(t.strip()) > 2
            )
        if "latam" in inherited_regions:
            hiring_targets.extend([r"latam", r"latin\s+america", r"latinoam[eé]rica"])
        if "south_america" in inherited_regions:
            hiring_targets.extend([r"south\s+america", r"sudam[eé]rica"])
        if "north_america" in inherited_regions:
            hiring_targets.append(r"north\s+america")
        if "europe" in inherited_regions:
            hiring_targets.extend([r"europe", r"european\s+union", r"eu"])
        if "emea" in inherited_regions:
            hiring_targets.append(r"emea")
        if "apac" in inherited_regions:
            hiring_targets.append(r"apac")
        hiring_targets.extend([r"worldwide", r"globally", r"anywhere\s+in\s+the\s+world"])
        hiring_targets = list(dict.fromkeys(hiring_targets))

        # 3. Unspecified remote locations ("Remote", "Fully Remote") or empty ATS location
        all_unspecified = bool(non_empty_locs) and all(is_unspecified_remote_location(loc) for loc in non_empty_locs)
        if not non_empty_locs:
            # Empty ATS location: inspect title and description
            title_explicit = bool(
                (direct_re and direct_re.search(t_str))
                or any(_segment_matches_region(t_str, rk) for rk in inherited_regions)
            )
            desc_explicit = bool(
                desc_str and (_matches_hiring_in_terms(desc_str, hiring_targets) or CROSS_BORDER_GLOBAL_RE.search(desc_str))
            )
            if title_explicit or desc_explicit:
                return True
            if RESTRICTED_LOCATION_RE.search(t_str):
                return False
            has_remote_hint = bool(
                re.search(r"\b(remote|remoto|worldwide|global|anywhere)\b", f"{t_str} {desc_str}", re.IGNORECASE)
            )
            if not has_remote_hint:
                return False
            return elig_mode != "strict"

        if all_unspecified:
            if desc_str and (_matches_hiring_in_terms(desc_str, hiring_targets) or CROSS_BORDER_GLOBAL_RE.search(desc_str)):
                return True
            if RESTRICTED_LOCATION_RE.search(t_str):
                # Title itself locks to a foreign region/country without eligible override
                if not ((direct_re and direct_re.search(t_str)) or any(_segment_matches_region(t_str, rk) for rk in inherited_regions)):
                    return False
            return elig_mode != "strict"

        # 4. ATS location named a SPECIFIC place that did NOT match our residency (e.g. 'Remote, US', 'Remote - Brazil', 'Remote, Pennsylvania')
        # Reject by default; allow override only on explicit cross-border / target-region hiring in description.
        if desc_str:
            if _matches_hiring_in_terms(desc_str, hiring_targets):
                return True
            # If the ATS location is a single non-matching LATAM country (e.g. 'Remote - Brazil' when searching Uruguay/all-LATAM),
            # do not let generic 'nearshore' alone override it; require explicit target or global contractor wording.
            loc_joined = " ".join(non_empty_locs)
            is_foreign_single_latam = bool(
                LATAM_SINGLE_COUNTRIES_RE.search(loc_joined)
                and not LATAM_REGION_RE.search(loc_joined)
                and not (direct_re and direct_re.search(loc_joined))
            )
            if is_foreign_single_latam:
                non_nearshore_global = re.search(
                    r"\b(worldwide\s+remote|global\s+remote|remote\s+worldwide|remote\s+globally|"
                    r"work\s+from\s+anywhere|anywhere\s+in\s+the\s+world|hire\s+globally|hiring\s+globally|"
                    r"hiring\s+contractors?\s+globally|international\s+contractor|global\s+contractor)\b",
                    desc_str,
                    re.IGNORECASE,
                )
                return bool(non_nearshore_global)

            if CROSS_BORDER_GLOBAL_RE.search(desc_str):
                return True

        return False

    def matches_location(
        self,
        title: str,
        location: str,
        loc_keywords: List[str],
        description: str = "",
        home_terms: Optional[List[str]] = None,
        geo_scope: Optional[str] = None,
        custom_countries: Optional[List[str]] = None,
        work_modes: Optional[List[str]] = None,
        remote_eligibility: str = "include_unspecified",
        secondary_locations: Optional[List[str]] = None,
    ) -> bool:
        """
        Check if a job posting's location and work mode match the candidate's residency
        and remote eligibility criteria.
        """
        home_re = build_home_region_re(home_terms)
        home_only_re = build_home_only_re(home_terms)
        loc_str = (location or "").strip()
        t_str = (title or "").strip()
        desc_str = (description or "").strip()
        extra_locs = [s.strip() for s in (secondary_locations or []) if s and s.strip()]
        all_locs = ([loc_str] if loc_str else []) + extra_locs
        all_locs_joined = " | ".join(all_locs)
        combined = f"{t_str} {all_locs_joined}".strip()
        loc_lower = all_locs_joined.lower()
        t_lower = t_str.lower()

        has_remote_indicator = bool(
            re.search(r"\b(remote|remoto|remota|work\s+from\s+home|wfh|telecommute)\b", combined, re.IGNORECASE)
            or any(is_global_remote_location(l) for l in all_locs)
        )
        is_explicit_onsite = bool(ONSITE_RE.search(t_str) or ONSITE_RE.search(loc_str))
        is_hybrid = bool(HYBRID_RE.search(t_str) or HYBRID_RE.search(loc_str))
        is_onsite = is_explicit_onsite or (bool(all_locs) and not has_remote_indicator and not is_hybrid)
        is_home = bool(home_only_re.search(combined))
        scope = (geo_scope or "").lower().strip()
        clean_countries = expand_country_terms(custom_countries) if custom_countries else []
        custom_re = build_terms_re(clean_countries)

        # 1. Work Mode Filtering (remote, hybrid, onsite)
        if work_modes is not None:
            modes = [m.lower().strip() for m in work_modes if m and m.strip()]
            if is_onsite:
                if "onsite" not in modes:
                    return False
                if custom_re:
                    return bool(custom_re.search(all_locs_joined))
                if scope == "global":
                    return True
                if scope == "latam":
                    return bool(LATAM_RE.search(all_locs_joined) or is_home)
                if scope == "latam_na":
                    return bool(LATAM_RE.search(all_locs_joined) or NORTH_AMERICA_RE.search(all_locs_joined) or is_home)
                return is_home

            if is_hybrid:
                if "hybrid" not in modes:
                    return False
                if custom_re:
                    return bool(custom_re.search(all_locs_joined))
                if scope == "global":
                    return True
                if scope == "latam":
                    return bool(LATAM_RE.search(all_locs_joined) or is_home)
                if scope == "latam_na":
                    return bool(LATAM_RE.search(all_locs_joined) or NORTH_AMERICA_RE.search(all_locs_joined) or is_home)
                return is_home

            # Remote posting
            if "remote" not in modes:
                return False
        else:
            if is_onsite:
                if custom_re:
                    return bool(custom_re.search(all_locs_joined))
                if not is_home:
                    return False
            if is_hybrid:
                if custom_re:
                    return bool(custom_re.search(all_locs_joined))
                if not is_home:
                    return False

        # For local home onsite/hybrid when work_modes is None
        if (is_onsite or is_hybrid) and work_modes is None and is_home:
            if not clean_countries or (custom_re and custom_re.search(all_locs_joined)):
                return True

        # 2. Specific Residence Countries (with upward regional & global inheritance for remote jobs)
        if clean_countries:
            inherited_regions = resolve_country_regions(custom_countries)
            return self._matches_remote_eligibility(
                title=t_str,
                all_locations=all_locs,
                description=desc_str,
                direct_re=custom_re,
                inherited_regions=inherited_regions,
                remote_eligibility=remote_eligibility,
                residency_allowed_terms=clean_countries,
                residency_allowed_regions=inherited_regions,
            )

        # 3. Geo Scope Resolution (no specific country selected)
        if geo_scope:
            if scope == "any":
                return "remote" in t_lower or "remote" in loc_lower or not (ONSITE_RE.search(t_str) or ONSITE_RE.search(all_locs_joined))

            if scope == "latam":
                # Open to the whole LATAM region + Americas (not NA-only) + Global/Worldwide
                # Single-country-only postings (e.g. 'Remote - Brazil', 'Remote - Argentina', 'Remote, US') are rejected.
                latam_regions = {"latam", "south_america", "americas"}
                return self._matches_remote_eligibility(
                    title=t_str,
                    all_locations=all_locs,
                    description=desc_str,
                    direct_re=None,
                    inherited_regions=latam_regions,
                    remote_eligibility=remote_eligibility,
                    residency_allowed_terms=None,
                    residency_allowed_regions=latam_regions,
                )

            if scope == "latam_na":
                # Open to whole LATAM region, North America (US/Canada), Americas, or Global/Worldwide
                latam_na_regions = {"latam", "south_america", "north_america", "americas"}
                return self._matches_remote_eligibility(
                    title=t_str,
                    all_locations=all_locs,
                    description=desc_str,
                    direct_re=NORTH_AMERICA_RE,
                    inherited_regions=latam_na_regions,
                    remote_eligibility=remote_eligibility,
                    residency_allowed_terms=None,
                    residency_allowed_regions={"latam", "south_america", "americas"},
                )

            if scope == "global":
                # Global remote without country lock: accepts Worldwide/Global/Anywhere,
                # plus unspecified 'Remote' when remote_eligibility == 'include_unspecified'.
                # Rejects country-locked postings like 'Remote, US', 'Remote, Afghanistan', 'Deutschland, remote'.
                return self._matches_remote_eligibility(
                    title=t_str,
                    all_locations=all_locs,
                    description=desc_str,
                    direct_re=None,
                    inherited_regions=set(),
                    remote_eligibility=remote_eligibility,
                    residency_allowed_terms=home_terms,
                    residency_allowed_regions={"latam", "south_america", "americas"} if home_terms else set(),
                )

        # 4. Legacy Keyword-based Resolution (CLI / direct callers without geo_scope or custom_countries)
        if loc_keywords:
            if any(k.lower() in ("all", "any", "*") for k in loc_keywords):
                return "remote" in t_lower or "remote" in loc_lower or not (ONSITE_RE.search(t_str) or ONSITE_RE.search(all_locs_joined))

            if not all_locs:
                if desc_str:
                    if self.has_residency_restriction(desc_str, loc_keywords, home_terms=home_terms):
                        return False
                    if (RESTRICTED_LOCATION_RE.search(desc_str) or ONSITE_RE.search(desc_str)) and not home_re.search(desc_str):
                        return False
                    if LATAM_OR_GLOBAL_RE.search(desc_str) or LATAM_OR_GLOBAL_RE.search(t_str):
                        wants_global = any(k.lower() in ("remote", "worldwide", "global", "anywhere") for k in loc_keywords)
                        if not wants_global:
                            return bool(home_re.search(f"{t_str} {desc_str}"))
                        return True
                    if any(k.lower() in desc_str.lower() or k.lower() in t_lower for k in loc_keywords):
                        return True
                else:
                    if RESTRICTED_LOCATION_RE.search(t_str) and not home_re.search(t_str):
                        return False
                    if LATAM_OR_GLOBAL_RE.search(t_str):
                        wants_global = any(k.lower() in ("remote", "worldwide", "global", "anywhere") for k in loc_keywords)
                        if not wants_global:
                            return bool(home_re.search(t_str))
                        return True
                    if any(k.lower() in t_lower for k in loc_keywords):
                        return True
                return False

            is_distributed_latam = bool(re.search(r"^\s*(?:latam|latin\s+america|south\s+america)\s*$", loc_str, re.IGNORECASE))
            if loc_str and not is_home and not has_remote_indicator and not is_distributed_latam:
                return False

            if self.has_residency_restriction(desc_str, loc_keywords, home_terms=home_terms):
                return False

            is_restricted = bool(RESTRICTED_LOCATION_RE.search(all_locs_joined) or RESTRICTED_LOCATION_RE.search(t_str))
            if is_restricted:
                if not home_re.search(combined):
                    return False
                return True

            if LATAM_OR_GLOBAL_RE.search(combined) or any(_segment_matches_region(l, "americas") for l in all_locs):
                wants_global = any(k.lower() in ("remote", "worldwide", "global", "anywhere") for k in loc_keywords)
                if not wants_global:
                    return bool(home_re.search(combined))
                return True

            return any(k.lower() in loc_lower or k.lower() in t_lower for k in loc_keywords)

        return "remote" in t_lower or "remote" in loc_lower

    def has_residency_restriction(
        self,
        text: str,
        location_keywords: Optional[List[str]] = None,
        home_terms: Optional[List[str]] = None,
        allowed_terms: Optional[List[str]] = None,
        allowed_regions: Optional[Set[str]] = None,
    ) -> bool:
        """
        Return True if the job description or form questions contain a hard residency,
        work-authorization, or clearance restriction that excludes the candidate.
        """
        if location_keywords and any(k.lower() in ("all", "any", "*") for k in location_keywords):
            return False
        if not text:
            return False

        clean_text = _strip_html(text)
        matches = list(RESIDENCY_RESTRICTION_RE.finditer(clean_text))
        if not matches:
            return False

        # Build regex for candidate's explicitly allowed terms/regions
        allowed_re = build_terms_re(allowed_terms) if allowed_terms else None
        effective_regions = set(allowed_regions or set())
        if not allowed_terms and not allowed_regions:
            effective_regions = {"latam", "south_america"}
            if home_terms:
                allowed_re = build_home_only_re(home_terms)

        # Split into sentences without breaking on abbreviations like "U.S."
        sentences = [
            s.strip()
            for s in re.split(r"(?<!\bU\.S)(?<!\b[A-Z])\.(?:\s+|$)|[\n\r;]+", clean_text)
            if s and s.strip()
        ]

        for m in matches:
            matched_phrase = m.group(0)

            # 1. If the restriction phrase itself requires the candidate's OWN selected country (e.g. user selected US or Brazil),
            # it does not exclude them.
            if allowed_re and allowed_re.search(matched_phrase):
                continue

            # 2. Check the same sentence/clause containing the restriction for an explicit multi-region allowance
            # (e.g. "Open to candidates in the U.S. or Latin America"), avoiding false overrides from unrelated paragraphs.
            containing_sentence = next((s for s in sentences if matched_phrase in s), "")
            if not containing_sentence:
                start = max(0, m.start() - 80)
                end = min(len(clean_text), m.end() + 80)
                containing_sentence = clean_text[start:end]

            sentence_allows_candidate = False
            if allowed_re and allowed_re.search(containing_sentence):
                sentence_allows_candidate = True
            elif any(_segment_matches_region(containing_sentence, rk) for rk in effective_regions if rk != "americas"):
                sentence_allows_candidate = True

            if not sentence_allows_candidate:
                return True

        return False

    def has_form_residency_restriction(
        self,
        questions_text: str,
        allowed_terms: Optional[List[str]] = None,
    ) -> bool:
        """
        Return True if ATS application form questions explicitly require US state residency,
        US citizenship, or security clearance (unless candidate explicitly targets the US).
        """
        if not questions_text:
            return False
        if allowed_terms:
            norm_terms = {_strip_accents(t.lower()) for t in allowed_terms}
            if norm_terms & {"united states", "usa", "us", "estados unidos"}:
                return False
        clean = _strip_html(questions_text)
        return bool(FORM_RESIDENCY_RESTRICTION_RE.search(clean))

    def extract_required_years(self, text: str) -> Optional[int]:
        """
        Extract the minimum required years of experience from a job title or description.
        Distinguishes required experience from preferred/bonus mentions.
        """
        if not text:
            return None
        clean_text = re.sub(r"<[^>]+>", " ", text)
        required_years: List[int] = []
        preferred_years: List[int] = []

        chunks = re.split(r"[\n\r.;•]+", clean_text)
        for chunk in chunks:
            chunk_lower = chunk.lower()
            is_preferred = any(
                k in chunk_lower
                for k in ["preferred", "nice to have", "plus", "bonus", "desirable", "preferable"]
            )
            for pattern in EXPERIENCE_PATTERNS:
                for match in pattern.finditer(chunk):
                    try:
                        yrs = int(match.group(1))
                        if 1 <= yrs <= 18:
                            if is_preferred:
                                preferred_years.append(yrs)
                            else:
                                required_years.append(yrs)
                    except ValueError:
                        continue

        if required_years:
            return min(required_years)
        if preferred_years:
            return min(preferred_years)
        return None

    def matches_experience(self, text: str, max_years: Optional[int]) -> bool:
        """
        Return True if the job's required years of experience is <= max_years.
        If max_years is None or the posting doesn't specify years, returns True.
        """
        if max_years is None:
            return True
        req_years = self.extract_required_years(text)
        if req_years is not None and req_years > max_years:
            return False
        return True
