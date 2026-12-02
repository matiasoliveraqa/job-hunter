"""
Tests for scanner matching and experience filtering logic.
"""

from src.scanners.ashby import AshbyScanner

# Candidate home city/country. In production these come from config/profile.json.
HOME = ["Montevideo", "Uruguay"]

def test_keyword_matching():
    scanner = AshbyScanner()
    assert scanner.matches_keywords("Senior Software Engineer", ["software", "python"]) is True
    assert scanner.matches_keywords("Data Analyst", ["software", "python"]) is False
    assert scanner.matches_keywords("QA Automation Lead", ["qa automation"]) is True
    assert scanner.matches_keywords("Senior Automation QA Engineer", ["QA Automation Engineer"]) is True
    assert scanner.matches_keywords("Lead QA", ["QA"]) is True
    assert scanner.matches_keywords("Software Quality Assurance Engineer", ["Quality Engineer"]) is True

    # Acronym expansions and loose role words
    assert scanner.matches_keywords("Senior QA Analyst", ["QA"]) is True
    assert scanner.matches_keywords("Quality Assurance Specialist", ["QA"]) is True
    assert scanner.matches_keywords("Senior QC Analyst", ["QC"]) is True
    assert scanner.matches_keywords("Quality Control Specialist", ["QC"]) is True
    assert scanner.matches_keywords("Software Quality Engineer", ["QE"]) is True
    assert scanner.matches_keywords("Senior QE Lead", ["Quality Engineer"]) is True
    assert scanner.matches_keywords("QIA Engineer", ["QIA"]) is True
    assert scanner.matches_keywords("Quality AI Specialist", ["QIA"]) is True
    assert scanner.matches_keywords("AI QA Engineer", ["QIA"]) is True
    assert scanner.matches_keywords("Quality IA Specialist", ["QIA"]) is True
    assert scanner.matches_keywords("Senior SDET", ["SDET"]) is True
    assert scanner.matches_keywords("Software Development Engineer in Test", ["SDET"]) is True
    assert scanner.matches_keywords("Lead Test Automation Specialist", ["Automation Engineer"]) is True
    assert scanner.matches_keywords("Manual Tester", ["Software Tester"]) is True
    assert scanner.matches_keywords("Lead Test Engineer", ["Test Engineer"]) is True

    # Negative non-matching checks
    qa_roles = ["QA", "SDET", "QE", "QC", "QIA", "Software Tester"]
    assert scanner.matches_keywords("Backend Engineer", qa_roles) is False
    assert scanner.matches_keywords("Frontend Engineer", qa_roles) is False
    assert scanner.matches_keywords("Product Manager", qa_roles) is False
    assert scanner.matches_keywords("DevOps Engineer", qa_roles) is False

def test_location_matching():
    scanner = AshbyScanner()
    # Scope 1: Apto LATAM y Global (discards US/EU/Asia exclusives, accepts LATAM and worldwide)
    latam_global_keywords = ["remote", "latam", "worldwide", "global", "anywhere", "uruguay"]
    assert scanner.matches_location("Backend Dev", "Remote - LATAM", latam_global_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "South America (Remote)", latam_global_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Remote (US & LATAM)", latam_global_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Remote - Worldwide", latam_global_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "United States (Remote)", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Anywhere in the US.", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Anywhere in the US", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Anywhere in the United States", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Remote, US", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Remote - US", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Remote in the US", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("Join us as QA Engineer", "Remote - Worldwide", latam_global_keywords, home_terms=HOME) is True
    assert scanner.matches_location("Remote Frontend Engineer", "New York Office", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("Staff Engineer", "Berlin, Germany Office", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("Senior QA Engineer", "São Paulo, Brazil onsite", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Draper, UT (Hybrid)", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("Senior Manager, Content Operations & QC, LATAM", "Mexico City, Mexico City, Mexico", latam_global_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Montevideo, Uruguay (Hybrid)", latam_global_keywords, home_terms=HOME) is True

    # Scope 2: Solo Latinoamérica (only explicit LATAM/Uruguay, rejects general worldwide)
    latam_only_keywords = ["latam", "latin america", "south america", "uruguay"]
    assert scanner.matches_location("QA Engineer", "Remote - LATAM", latam_only_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Montevideo, Uruguay", latam_only_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Remote - Worldwide", latam_only_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "United States (Remote)", latam_only_keywords, home_terms=HOME) is False

    # Scope 3: Cualquier país / Sin filtro (allows remote anywhere)
    any_keywords = ["any"]
    assert scanner.matches_location("QA Engineer", "United States (Remote)", any_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "London, UK (Remote)", any_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Tokyo, Japan (Remote)", any_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "New York Office (Onsite)", any_keywords, home_terms=HOME) is False

def test_residency_restriction():
    scanner = AshbyScanner()
    assert scanner.has_residency_restriction("What is your state of residence within the United States?", home_terms=HOME) is True
    assert scanner.has_residency_restriction("Candidates must reside in the US to be considered.", home_terms=HOME) is True
    assert scanner.has_residency_restriction("Location: Anywhere in the US.", home_terms=HOME) is True
    assert scanner.has_residency_restriction("<p><strong>Location</strong></p><p>Anywhere in the US. This role requires travel.</p>", home_terms=HOME) is True
    assert scanner.has_residency_restriction("US based candidates only.", home_terms=HOME) is True
    assert scanner.has_residency_restriction("Remote within the United States.", home_terms=HOME) is True
    assert scanner.has_residency_restriction("Open to candidates in the US or Latin America.", home_terms=HOME) is False
    assert scanner.has_residency_restriction("Open to remote candidates across Latin America.", home_terms=HOME) is False
    assert scanner.has_residency_restriction("Vaga exclusiva para residentes no Brasil (Contrato CLT)", home_terms=HOME) is True
    assert scanner.has_residency_restriction("This role requires on-site availability in São Paulo.", home_terms=HOME) is True

    # "any" scope ignores residency restrictions
    assert scanner.has_residency_restriction("Candidates must reside in the US to be considered.", ["any"], home_terms=HOME) is False

def test_applicator_custom_questions():
    from src.core.config import load_candidate_profile
    from src.automation.applicators.greenhouse_applicator import GreenhouseApplicator
    profile = load_candidate_profile()
    profile.open_questions.education_level = "Bachelor's Degree in Computer Science"
    app = GreenhouseApplicator(None, profile)
    assert app._generate_open_question_answer("Why Hone? Tell us what you know about what we do and how that aligns with your career path.") is not None
    assert app._generate_open_question_answer("Level of education * Indicate your highest level of education completed.") is not None
    assert app._desired_dropdown_choice("Remote work * Does your current home setup allow you to work remotely?") == ["Yes"]
    assert app._desired_dropdown_choice("Are you legally authorized to work in the United States?") == ["No"]
    assert app._desired_dropdown_choice("Will you now or in the future require employer sponsorship for a work visa?") == ["No"]

def test_experience_extraction_and_filtering():
    scanner = AshbyScanner()
    assert scanner.extract_required_years("We require 10+ years of experience in backend systems.") == 10
    assert scanner.matches_experience("We require 10+ years of experience in backend systems.", max_years=7) is False

    assert scanner.extract_required_years("Minimum of 8 years of professional software experience.") == 8
    assert scanner.matches_experience("Minimum of 8 years of professional software experience.", max_years=7) is False

    assert scanner.extract_required_years("5+ years of experience with React and TypeScript.") == 5
    assert scanner.matches_experience("5+ years of experience with React and TypeScript.", max_years=7) is True

    assert scanner.extract_required_years("6-9 years of experience building web apps.") == 6
    assert scanner.matches_experience("6-9 years of experience building web apps.", max_years=7) is True

    assert scanner.extract_required_years("Looking for a passionate Full Stack Engineer.") is None
    assert scanner.matches_experience("Looking for a passionate Full Stack Engineer.", max_years=7) is True

    # Required vs preferred
    mixed_text = "Required: 2+ years of QA experience. Preferred: 8+ years of test architecture experience."
    assert scanner.extract_required_years(mixed_text) == 2
    assert scanner.matches_experience(mixed_text, max_years=7) is True

def test_captcha_model_and_filtering():
    from src.core.models import JobPosting, ATSPlatform

    jp1 = JobPosting(
        ats=ATSPlatform.ASHBY,
        company="test-ashby",
        title="QA Engineer",
        location="Remote",
        url="https://jobs.ashbyhq.com/test-ashby/123",
        has_captcha=False,
    )
    jp2 = JobPosting(
        ats=ATSPlatform.LEVER,
        company="test-lever",
        title="QA Automation Engineer",
        location="Remote",
        url="https://jobs.lever.co/test-lever/456",
        has_captcha=True,
    )
    jp3 = JobPosting(
        ats=ATSPlatform.WORKABLE,
        company="test-workable",
        title="Senior QA Engineer",
        location="Remote",
        url="https://apply.workable.com/test-workable/j/789/",
        has_captcha=True,
    )
    assert jp1.has_captcha is False
    assert jp2.has_captcha is True
    assert jp3.has_captcha is True

    # When allow_captcha is False (default), jp2 and jp3 are excluded
    allow_captcha = False
    filtered = [p for p in [jp1, jp2, jp3] if (allow_captcha or not p.has_captcha)]
    assert filtered == [jp1]

    # When allow_captcha is True, all are kept
    allow_captcha = True
    filtered_all = [p for p in [jp1, jp2, jp3] if (allow_captcha or not p.has_captcha)]
    assert filtered_all == [jp1, jp2, jp3]


def test_location_fixes_a1_residency_phrases():
    scanner = AshbyScanner()
    phrases = [
        ("Candidates must be authorized to work in the United States.", True),
        ("We are only able to hire US-based employees at this time.", True),
        ("Applicants must be legally authorized to work in the U.S.", True),
        ("Must be eligible to work in the US without sponsorship.", True),
        ("We can only consider candidates who reside in the United States.", True),
        ("Employment is contingent on US work authorization.", True),
        ("This role is open to candidates located anywhere in the U.S.", True),
        ("You must be based in North America.", True),
        ("This position is remote within the United States.", True),
        ("Remote (US only).", True),
        ("Open to candidates across Latin America.", False),
    ]
    for text, expected in phrases:
        assert scanner.has_residency_restriction(text, home_terms=HOME) is expected, f"Failed on phrase: {text}"


def test_location_fixes_a2_a3_a4():
    from src.scanners.base import RESTRICTED_LOCATION_RE
    scanner = AshbyScanner()
    latam_keywords = ["remote", "latam", "worldwide", "global", "anywhere", "uruguay"]

    # A2: anywhere in the U.S. and anywhere in the U.S. market
    assert RESTRICTED_LOCATION_RE.search("anywhere in the U.S.") is not None
    assert RESTRICTED_LOCATION_RE.search("anywhere in the U.S. market") is not None
    assert scanner.matches_location("QA Engineer", "Anywhere in the U.S.", latam_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Anywhere in the U.S. market", latam_keywords, home_terms=HOME) is False

    # A3: US-Remote anchor test
    assert scanner.matches_location("QA Engineer", "US-Remote", latam_keywords, home_terms=HOME) is False

    # A4: North America rejected; Americas (not North America) accepted as covering LATAM
    assert scanner.matches_location("QA Engineer", "Remote - North America", latam_keywords, home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Remote - Americas", latam_keywords, home_terms=HOME) is True

    # A4: Empty location with compatible title/description does NOT get filtered
    assert scanner.matches_location(
        "QA Engineer",
        "",
        latam_keywords,
        description="Role open to Latin America remote candidates."
    ) is True

    # Control cases that must continue to pass
    assert scanner.matches_location("QA Engineer", "Remote - LATAM", latam_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "South America (Remote)", latam_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Remote (Worldwide)", latam_keywords, home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Montevideo, Uruguay", latam_keywords, home_terms=HOME) is True


def test_location_empty_loc_and_empty_description():
    scanner = AshbyScanner()
    kw = ["remote", "latam", "worldwide", "global", "anywhere", "uruguay"]

    # When both location and description are empty strings:
    assert scanner.matches_location("Remote QA Engineer", "", kw, description="", home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer - LATAM", "", kw, description="", home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "", kw, description="", home_terms=HOME) is False

    # Control cases that must continue passing:
    assert scanner.matches_location("QA Engineer", "Remote - LATAM", kw, description="", home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "South America (Remote)", kw, description="", home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Remote (Worldwide)", kw, description="", home_terms=HOME) is True
    assert scanner.matches_location("QA Engineer", "Montevideo, Uruguay", kw, description="", home_terms=HOME) is True

    # Control cases that must continue being filtered out:
    assert scanner.matches_location("QA Engineer", "US-Remote", kw, description="", home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Remote - North America", kw, description="", home_terms=HOME) is False
    assert scanner.matches_location("QA Engineer", "Austin, TX", kw, description="", home_terms=HOME) is False


def test_new_scanners_and_orchestrator():
    from src.core.models import ATSPlatform, CandidateProfile, PersonalInfo, SearchCriteria
    from src.scanners.orchestrator import ScannerOrchestrator
    from src.scanners.workable import WorkableScanner
    from src.scanners.breezy import BreezyScanner
    from src.scanners.recruitee import RecruiteeScanner
    from src.scanners.bamboohr import BambooHRScanner

    scanners = [WorkableScanner(), BreezyScanner(), RecruiteeScanner(), BambooHRScanner()]
    expected = [ATSPlatform.WORKABLE, ATSPlatform.BREEZY, ATSPlatform.RECRUITEE, ATSPlatform.BAMBOOHR]
    for s, p in zip(scanners, expected):
        assert s.platform == p
        assert s.matches_keywords("QA Engineer", ["QA"]) is True

    profile = CandidateProfile(
        personal_info=PersonalInfo(full_name="Test", email="test@example.com", location="Montevideo, Uruguay", linkedin_url="https://linkedin.com/in/test"),
        search_criteria=SearchCriteria(target_roles=["QA"]),
    )
    orch = ScannerOrchestrator(profile)
    for plat in ["ashby", "greenhouse", "lever", "workable", "breezy", "recruitee", "bamboohr"]:
        assert plat in orch.scanners


def test_dynamic_geo_scope_and_filters():
    scanner = AshbyScanner()
    kw = ["remote", "latam", "worldwide", "global", "anywhere"]

    # 1. Scope LATAM (region-wide): accepts whole-region LATAM, Americas, Global, and unspecified remote;
    #    rejects single-country locks (US, Germany, Argentina, Brazil, Pennsylvania, etc.) and residency locks
    assert scanner.matches_location("QA Engineer", "Remote - LATAM", kw, geo_scope="latam") is True
    assert scanner.matches_location("QA Engineer", "South America (Remote)", kw, geo_scope="latam") is True
    assert scanner.matches_location("QA Engineer", "Remote - Americas", kw, geo_scope="latam") is True
    assert scanner.matches_location("QA Engineer", "Remote - Argentina", kw, geo_scope="latam") is False
    assert scanner.matches_location("QA Engineer", "Remote - Brazil", kw, geo_scope="latam") is False
    assert scanner.matches_location("QA Engineer", "Remote - Germany", kw, geo_scope="latam") is False
    assert scanner.matches_location("QA Engineer", "Remote - US", kw, geo_scope="latam") is False
    assert scanner.matches_location("QA Engineer", "Remote, Pennsylvania", kw, geo_scope="latam") is False
    assert scanner.matches_location("QA Engineer", "Deutschland, remote", kw, geo_scope="latam") is False
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="latam") is True
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="latam", remote_eligibility="strict") is False
    assert scanner.matches_location("QA Engineer", "Remote - Worldwide", kw, geo_scope="latam") is True
    assert scanner.matches_location("QA Engineer", "Remote - Worldwide", kw, geo_scope="latam", remote_eligibility="strict") is True
    assert scanner.matches_location("QA Engineer", "Worldwide (Remote)", kw, geo_scope="latam") is True
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="latam", description="We are an AI company based in the United States. This is a 100% remote position.") is True
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="latam", description="Must reside in the United States.") is False
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="latam", description="Candidates must be authorized to work in the United States.") is False

    # 2. Scope LATAM + North America: accepts region-wide LATAM, NA, Americas, Global, and unspecified remote;
    #    rejects other regions and US-only residency locks
    assert scanner.matches_location("QA Engineer", "Remote - LATAM", kw, geo_scope="latam_na") is True
    assert scanner.matches_location("QA Engineer", "Remote - United States", kw, geo_scope="latam_na") is True
    assert scanner.matches_location("QA Engineer", "Remote - Canada", kw, geo_scope="latam_na") is True
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="latam_na") is True
    assert scanner.matches_location("QA Engineer", "Remote - Germany", kw, geo_scope="latam_na") is False
    assert scanner.matches_location("QA Engineer", "London, UK (Remote)", kw, geo_scope="latam_na") is False
    assert scanner.matches_location("QA Engineer", "Remote - United States", kw, geo_scope="latam_na", description="Must reside in the United States.") is False
    assert scanner.matches_location("QA Engineer", "Remote - United States", kw, geo_scope="latam_na", description="We are based in the US. Hiring contractors globally.") is True

    # 3. Scope Global (no country lock): accepts Worldwide/Global/Anywhere and unspecified Remote,
    #    rejects country-locked postings (US, Germany, China, Afghanistan, GE)
    assert scanner.matches_location("QA Engineer", "Worldwide (Remote)", kw, geo_scope="global") is True
    assert scanner.matches_location("QA Engineer", "Remote - Global", kw, geo_scope="global") is True
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="global") is True
    assert scanner.matches_location("QA Engineer", "Remote", kw, geo_scope="global", remote_eligibility="strict") is False
    assert scanner.matches_location("QA Engineer", "Remote, US", kw, geo_scope="global") is False
    assert scanner.matches_location("QA Engineer", "Remote - Germany", kw, geo_scope="global") is False
    assert scanner.matches_location("QA Engineer", "Remote - China", kw, geo_scope="global") is False
    assert scanner.matches_location("QA Engineer", "Remote, Afghanistan", kw, geo_scope="global") is False
    assert scanner.matches_location("QA Engineer", "Remote job, GE", kw, geo_scope="global") is False

    # 4. Custom Countries filter (e.g. Germany, Japan, Uruguay with upward regional inheritance)
    assert scanner.matches_location("QA Engineer", "Berlin, Germany", kw, geo_scope="global", custom_countries=["Alemania", "Germany"], work_modes=["remote", "onsite"]) is True
    assert scanner.matches_location("QA Engineer", "Berlin, Germany", kw, geo_scope="global", custom_countries=["Alemania"], work_modes=["remote", "onsite"]) is True
    assert scanner.matches_location("QA Engineer", "Remote - Europe", kw, geo_scope="global", custom_countries=["Alemania"], work_modes=["remote"]) is True
    assert scanner.matches_location("QA Engineer", "Tokyo, Japan", kw, geo_scope="global", custom_countries=["Japón"], work_modes=["remote", "onsite"]) is True
    assert scanner.matches_location("QA Engineer", "Remote - Tokyo, Japan", kw, geo_scope="global", custom_countries=["Japón"]) is True
    assert scanner.matches_location("QA Engineer", "Remote - Argentina", kw, geo_scope="global", custom_countries=["Alemania", "Germany"]) is False

    # 5. Work modes: On-site in Global scope allows onsite from any country
    assert scanner.matches_location("QA Engineer", "Beijing, China", kw, geo_scope="global", work_modes=["onsite"]) is True

    # 6. Discard false positives where 'Global' is part of the job title/product (e.g. C6bank)
    assert scanner.matches_location(
        "Senior Quality Assurance Engineer | Hélix Conta Global",
        "São Paulo, Brazil",
        kw,
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote", "hybrid", "onsite"],
    ) is False

    # 7. Accept real unconstrained worldwide remote jobs when country whitelist is active
    assert scanner.matches_location(
        "Lead QA Engineer (AI native)",
        "Worldwide (Remote)",
        kw,
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote", "hybrid", "onsite"],
    ) is True

    # 8. Discard on-site positions in a different country when a country filter is selected
    assert scanner.matches_location(
        "QA Engineer",
        "São Paulo, Brazil (On-site)",
        kw,
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote", "hybrid", "onsite"],
    ) is False


def test_detect_work_mode():
    scanner = AshbyScanner()

    # Remote detection
    assert scanner.detect_work_mode("Frontend Engineer", "Remote") == "remote"
    assert scanner.detect_work_mode("QA Automation Engineer", "Montevideo, Uruguay (Remote)") == "remote"
    assert scanner.detect_work_mode("Full Stack Developer", "Worldwide") == "remote"
    assert scanner.detect_work_mode("Backend Engineer (Remote)", "Buenos Aires, Argentina") == "remote"
    assert scanner.detect_work_mode("Software Engineer", "") == "remote"

    # Hybrid detection
    assert scanner.detect_work_mode("Frontend Engineer", "CDMX, Mexico (Hybrid)") == "hybrid"
    assert scanner.detect_work_mode("Hybrid QA Lead", "Montevideo, Uruguay") == "hybrid"

    # Onsite detection
    assert scanner.detect_work_mode("Frontend Engineer", "Ciudad de Mexico") == "onsite"
    assert scanner.detect_work_mode("Software Engineer", "São Paulo, Brazil") == "onsite"
    assert scanner.detect_work_mode("QA Engineer (On-site)", "Bogota, Colombia") == "onsite"

    # JobPosting serialization test
    from src.core.models import JobPosting, ATSPlatform
    jp = JobPosting(
        ats=ATSPlatform.ASHBY,
        company="test-co",
        title="Frontend Engineer",
        location="CDMX, Mexico",
        url="https://jobs.ashbyhq.com/test-co/1",
        work_mode=scanner.detect_work_mode("Frontend Engineer", "CDMX, Mexico"),
    )
    assert jp.work_mode == "onsite"
    dump = jp.model_dump()
    assert dump["work_mode"] == "onsite"


def test_bamboohr_location_matching():
    from src.scanners.bamboohr import BambooHRScanner
    scanner = BambooHRScanner()
    kw = ["remote", "latam", "worldwide", "global", "anywhere"]

    # Region-wide LATAM accepted in geo_scope='latam'; single LATAM country Peru only accepted when Peru is selected
    assert scanner.matches_location(
        "QA Engineer",
        "Remote - LATAM",
        kw,
        geo_scope="latam",
        home_terms=HOME,
    ) is True
    assert scanner.matches_location(
        "QA Engineer",
        "Lima, Peru (Remote)",
        kw,
        geo_scope="latam",
        home_terms=HOME,
    ) is False
    assert scanner.matches_location(
        "QA Engineer",
        "Lima, Peru (Remote)",
        kw,
        geo_scope="latam",
        custom_countries=["Peru"],
        home_terms=HOME,
    ) is True

    # Europe/Asia via atsLocation -> rejected in LATAM and LATAM+NA
    assert scanner.matches_location(
        "QA Engineer",
        "Warsaw, Poland (Remote)",
        kw,
        geo_scope="latam",
        home_terms=HOME,
    ) is False
    assert scanner.matches_location(
        "QA Engineer",
        "Bengaluru, India (Remote)",
        kw,
        geo_scope="latam_na",
        home_terms=HOME,
    ) is False

    # North America via atsLocation -> rejected in LATAM, accepted in LATAM+NA
    assert scanner.matches_location(
        "QA Engineer",
        "Toronto, Canada (Remote)",
        kw,
        geo_scope="latam",
        home_terms=HOME,
    ) is False
    assert scanner.matches_location(
        "QA Engineer",
        "Toronto, Canada (Remote)",
        kw,
        geo_scope="latam_na",
        home_terms=HOME,
    ) is True


def test_residency_inheritance_cross_border_and_strict_eligibility():
    scanner = AshbyScanner()
    kw = ["remote", "latam", "worldwide", "global", "anywhere"]

    # Selecting Uruguay inherits South America, LATAM, Americas, and Global/Worldwide
    for ok_loc in [
        "Montevideo, Uruguay (Remote)",
        "Remote - Uruguay",
        "Remote - LATAM",
        "South America (Remote)",
        "Remote - Americas",
        "Remote (US & LATAM)",
        "Worldwide (Remote)",
        "Anywhere (Remote)",
    ]:
        assert scanner.matches_location(
            "Senior QA Engineer",
            ok_loc,
            kw,
            geo_scope="latam",
            custom_countries=["Uruguay"],
            work_modes=["remote"],
            remote_eligibility="strict",
        ) is True, f"Expected Uruguay inheritance to accept: {ok_loc}"

    # Rejects foreign countries and other single LATAM countries
    for bad_loc in [
        "Remote, US",
        "Remote, United States",
        "USA- Remote",
        "Remote (United States | Canada)",
        "Remote, Pennsylvania",
        "Florida - Remote; Indiana - Remote; Monroe, LA",
        "Deutschland, remote",
        "Estonia (Remote)",
        "Remote, Afghanistan",
        "Remote job, GE",
        "Remote - Brazil",
        "Mexico (Remote)",
        "Argentina - Fully Remote",
        "Argentina, Colombia (Remote)",
    ]:
        assert scanner.matches_location(
            "Senior QA Engineer",
            bad_loc,
            kw,
            geo_scope="latam",
            custom_countries=["Uruguay"],
            work_modes=["remote"],
            remote_eligibility="include_unspecified",
        ) is False, f"Expected Uruguay filter to reject: {bad_loc}"

    # Cross-border hiring signal overrides US HQ location when no residency lock exists
    assert scanner.matches_location(
        "Senior QA Automation Engineer",
        "Remote, US",
        kw,
        description="We are a US startup hiring international contractors across LATAM via Deel.",
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="strict",
    ) is True

    # Marketing blurb mentioning LATAM customers must NOT override Remote, US
    assert scanner.matches_location(
        "Senior QA Automation Engineer",
        "Remote, US",
        kw,
        description="Our payments platform serves millions of customers across Latin America. Full-time remote role.",
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="include_unspecified",
    ) is False

    # Hard US residency restriction overrides cross-border mentions in another paragraph
    assert scanner.matches_location(
        "Senior QA Automation Engineer",
        "Remote, US",
        kw,
        description="We serve clients in Latin America. Candidates must reside in the U.S. to be eligible. We use Deel for EMEA contractors.",
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="include_unspecified",
    ) is False

    # Secondary locations containing LATAM allow multi-region postings
    assert scanner.matches_location(
        "QA Engineer",
        "Remote, US",
        kw,
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="strict",
        secondary_locations=["Remote - LATAM"],
    ) is True

    # Explicit 'Remote LATAM' in title overrides single-city LATAM ATS placeholder
    assert scanner.matches_location(
        "Senior QA Automation Engineer | Remote LATAM Only",
        "Lima, Peru (Remote)",
        kw,
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="strict",
    ) is True

    # No visa sponsorship alone does NOT reject a remote LATAM contractor role
    assert scanner.matches_location(
        "QA Engineer",
        "Remote - LATAM",
        kw,
        description="We do not offer visa sponsorship. Open to remote engineers across Latin America.",
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
    ) is True

    # Unspecified Remote depends on remote_eligibility mode
    assert scanner.matches_location(
        "QA Engineer",
        "Remote",
        kw,
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="include_unspecified",
    ) is True
    assert scanner.matches_location(
        "QA Engineer",
        "Remote",
        kw,
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="strict",
    ) is False

    # Form question residency locks (Greenhouse ?questions=true)
    assert scanner.has_form_residency_restriction("What is your state of residence within the United States?") is True
    assert scanner.has_form_residency_restriction("Active Secret security clearance is required.") is True
    assert scanner.has_form_residency_restriction("What is your state of residence within the United States?", allowed_terms=["United States"]) is False
    assert scanner.has_form_residency_restriction("What is your LinkedIn URL?") is False


def test_role_word_boundaries_and_non_it_industry_filter():
    scanner = AshbyScanner()
    qa_roles = [
        "QA", "SDET", "QA Automation", "Test Engineer", "Automation Engineer",
        "QA Analyst", "Quality Engineer", "QE", "QC", "QIA", "Software Tester",
    ]

    # Word boundary checks: must NOT match substrings like Test in Testosterone or loose non-QA roles
    for bad_title in [
        "Testosterone Replacement Therapy (TRT) | DEA Registered",
        "Contest Manager",
        "Latest Product Updates Editor",
        "Finance Systems Analyst - Integrations and Automation",
        "Marketing Automation Manager",
        "Associate Construction Material Testing Technician (Travel Required)",
        "Quality Manager - Construction Materials Testing",
        "Quality Evaluator – Fluent English (Ecuador)",
        "Manager, FCC Monitoring & Testing, Americas",
        "RN/NP Clinical Quality Reviewer",
        "Clinical Quality Supervisor",
        "Clinical Quality Analyst",
        "R White Test 3/14/23",
        "Dan test test",
    ]:
        assert scanner.matches_keywords(bad_title, qa_roles) is False, f"Keyword matcher should reject: {bad_title}"

    # Valid software QA / testing titles MUST continue matching
    for good_title in [
        "Senior Test Engineer",
        "Software Test Engineer (Remote)",
        "QA / Test Engineer",
        "Senior QA Engineer",
        "Senior QA Automation Engineer",
        "QA/QC Software Tester",
        "Lead Test Automation Specialist",
        "Manual Tester",
        "Staff Software Development Engineer in Test (SDET)",
        "Mobile QA (iOS/Android)",
    ]:
        assert scanner.matches_keywords(good_title, qa_roles) is True, f"Keyword matcher should accept: {good_title}"

    # Industry filter (software_it): rejects non-IT QA/QC/Automation across title, department, and body
    assert scanner.matches_industry("Senior Director, Clinical Quality Assurance (CQA)", department="Clinical", description="FDA GCP trials", industry="software_it") is False
    assert scanner.matches_industry("Quality Control & Safety Manager", department="Operations", description="Construction site safety and concrete testing", industry="software_it") is False
    assert scanner.matches_industry("Associate Director, Quality Assurance, CMC", department="Biopharma", description="GMP biologics manufacturing", industry="software_it") is False
    assert scanner.matches_industry("Financial Crimes Quality Assurance (QA) Analyst I", department="Compliance", description="AML and sanctions reviews", industry="software_it") is False
    assert scanner.matches_industry(
        "QA Specialist",
        department="Operations",
        description="Manage HACCP food safety audits, plant hygiene, and packaging line inspections in our dairy facility.",
        industry="software_it",
    ) is False
    assert scanner.matches_industry(
        "Automation Engineer",
        department="Plant Engineering",
        description="Program Siemens PLC and SCADA systems on our high-speed manufacturing line and assembly floor.",
        industry="software_it",
    ) is False

    # Industry filter (software_it): accepts real software QA roles (including healthtech software QA)
    assert scanner.matches_industry(
        "QA Engineer",
        department="Engineering",
        description="Build Playwright end-to-end tests and validate REST APIs in CI/CD pipelines using GitHub Actions and Jira.",
        industry="software_it",
    ) is True
    assert scanner.matches_industry(
        "Software QA Engineer",
        department="Engineering",
        description="Test our clinical patient web application, REST APIs, SQL database, and automated regression suites in Playwright.",
        industry="software_it",
    ) is True
    assert scanner.matches_industry(
        "Quality Engineer",
        department="",
        description="Own automated testing and regression testing for our SaaS web and mobile app using Cypress, Postman, and Jira.",
        industry="software_it",
    ) is True

    # Empty description fallback: keep ambiguous title if neither title nor department names a non-IT domain
    assert scanner.matches_industry("QA Analyst", department="", description="", industry="software_it") is True
    assert scanner.matches_industry("QA Analyst", department="Construction", description="", industry="software_it") is False

    # Industry filter disabled ('all') allows non-IT roles
    assert scanner.matches_industry("Quality Control & Safety Manager", department="Construction", description="Concrete testing", industry="all") is True


async def test_greenhouse_scanner_filters_non_it_and_form_residency_lock():
    from src.scanners.greenhouse import GreenhouseScanner

    class _MockResp:
        def __init__(self, status, payload):
            self.status = status
            self._payload = payload

        async def json(self):
            return self._payload

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class _MockSession:
        def get(self, url, timeout=None):
            if "questions=true" in url:
                if "/jobs/102?" in url:
                    return _MockResp(200, {
                        "questions": [
                            {"label": "What is your state of residence within the United States?", "required": True}
                        ]
                    })
                return _MockResp(200, {
                    "questions": [
                        {"label": "LinkedIn Profile", "required": False}
                    ]
                })
            return _MockResp(200, {
                "jobs": [
                    {
                        "id": 101,
                        "title": "Senior QA Automation Engineer",
                        "location": {"name": "Remote - LATAM"},
                        "departments": [{"name": "Engineering"}],
                        "offices": [],
                        "content": "<p>Build Playwright tests for our web app and REST APIs in CI/CD.</p>",
                        "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/101",
                    },
                    {
                        "id": 102,
                        "title": "QA Engineer",
                        "location": {"name": "Remote"},
                        "departments": [{"name": "Engineering"}],
                        "offices": [],
                        "content": "<p>Test our SaaS platform with Cypress and Jira.</p>",
                        "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/102",
                    },
                    {
                        "id": 103,
                        "title": "Testosterone Replacement Therapy (TRT) | DEA Registered",
                        "location": {"name": "Remote - US"},
                        "departments": [{"name": "Clinical"}],
                        "offices": [],
                        "content": "<p>Clinical telehealth physician role.</p>",
                        "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/103",
                    },
                    {
                        "id": 104,
                        "title": "QA Specialist",
                        "location": {"name": "Remote - LATAM"},
                        "departments": [{"name": "Food Safety"}],
                        "offices": [],
                        "content": "<p>HACCP audits and manufacturing plant packaging line inspection.</p>",
                        "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/104",
                    },
                    {
                        "id": 105,
                        "title": "Senior QA Engineer",
                        "location": {"name": "Remote, US"},
                        "departments": [{"name": "Engineering"}],
                        "offices": [],
                        "content": "<p>Full-time US software QA role with Playwright.</p>",
                        "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/105",
                    },
                ]
            })

    scanner = GreenhouseScanner()
    roles = ["QA", "SDET", "QA Automation", "Test Engineer"]
    postings = await scanner.scan_company(
        _MockSession(),
        "acme",
        role_keywords=roles,
        location_keywords=["remote", "latam", "global"],
        geo_scope="latam",
        custom_countries=["Uruguay"],
        work_modes=["remote"],
        remote_eligibility="include_unspecified",
        industry="software_it",
    )
    assert len(postings) == 1
    assert postings[0].title == "Senior QA Automation Engineer"
    assert postings[0].url.endswith("/101")


async def test_greenhouse_offices_and_boilerplate_do_not_bypass_work_mode_or_region():
    from src.scanners.greenhouse import GreenhouseScanner

    class _MockResp:
        def __init__(self, status, payload):
            self.status = status
            self._payload = payload

        async def json(self):
            return self._payload

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class _MockSession:
        def get(self, url, timeout=None):
            if "questions=true" in url:
                return _MockResp(200, {"questions": []})
            return _MockResp(200, {
                "jobs": [
                    {
                        "id": 201,
                        "title": "Ubuntu Linux Kernel Test Engineer",
                        "location": {"name": "Home Based - APAC; Office Based - Beijing, China; Office Based - Taipei, Taiwan"},
                        "departments": [{"name": "Devices Engineering"}],
                        "offices": [{"name": "Home Based - Worldwide", "location": None}],
                        "content": "<p>Collaborate with a globally distributed team. This role will be based remotely in the APAC region. Linux, Git, CI/CD, Python.</p>",
                    },
                    {
                        "id": 202,
                        "title": "Kernel Build Automation Engineer - Ubuntu Linux",
                        "location": {"name": "Home based - EMEA"},
                        "departments": [{"name": "Devices Engineering"}],
                        "offices": [{"name": "Home Based - Worldwide", "location": None}],
                        "content": "<p>Globally distributed engineering team using Python, CI/CD, Git, software build pipelines.</p>",
                    },
                    {
                        "id": 203,
                        "title": "AI-Native QA Automation Engineer",
                        "location": {"name": "South Africa/Bulgaria/Poland/ Spain"},
                        "departments": [{"name": "Technology"}],
                        "offices": [{"name": "Remote", "location": None}],
                        "content": "<p>Partners include Corpay, Worldpay, Deel, and Flywire. Playwright, API, CI/CD.</p>",
                    },
                    {
                        "id": 204,
                        "title": "Senior AI Systems Quality Engineer",
                        "location": {"name": "United States"},
                        "departments": [{"name": "Engineering"}],
                        "offices": [{"name": "US/ Remote", "location": "Boston, Massachusetts, United States"}],
                        "content": "<p>Work from anywhere flexibility. Software testing, Playwright, REST API, SQL.</p>",
                    },
                ]
            })

    scanner = GreenhouseScanner()
    roles = ["QA", "QA Automation", "Test Engineer", "Automation Engineer", "Quality Engineer"]
    postings = await scanner.scan_company(
        _MockSession(),
        "canonical-like",
        role_keywords=roles,
        location_keywords=["remote", "latam", "global"],
        geo_scope="latam",
        work_modes=["remote"],
        remote_eligibility="include_unspecified",
        industry="software_it",
    )
    assert postings == []

    # Direct filter regression checks for boilerplate phrases on foreign-locked Ashby locations
    assert scanner.matches_location(
        "QA Engineer - Core Database (remote)",
        "EMEA",
        ["remote", "latam"],
        description="ClickHouse is a globally distributed company and remote-friendly.",
        geo_scope="latam",
        work_modes=["remote"],
    ) is False
    assert scanner.matches_location(
        "Sr. QA Automation Engineer",
        "Los Angeles, California, United States (Remote)",
        ["remote", "latam"],
        description="Lead QA across onsite and offshore teams for our B2B brands.",
        geo_scope="latam",
        work_modes=["remote"],
    ) is False
    assert scanner.matches_location(
        "QA Automation Engineer",
        "Japan (Remote)",
        ["remote", "latam"],
        description="This isn't a passport-optional, work-from-anywhere-on-Earth kind of remote.",
        geo_scope="latam",
        work_modes=["remote"],
    ) is False
    assert scanner.matches_industry(
        "Accounting Automation Engineer",
        department="Finance",
        description="Automate accounting ledgers and invoices.",
        industry="software_it",
    ) is False
    # Legitimate cross-border LATAM role still passes even when primary ATS location lists one LATAM country
    assert scanner.matches_location(
        "Senior QA Automation Engineer",
        "Mexico (Remote)",
        ["remote", "latam"],
        description="Full-time independent contractor engagement for candidates based in Latin America or the Caribbean.",
        geo_scope="latam",
        work_modes=["remote"],
    ) is True
    # detect_work_mode recognizes 'Office Based' (space) as onsite and 'Home based' as remote
    assert scanner.detect_work_mode("Test Engineer", "Home Based - APAC; Office Based - Beijing, China") == "onsite"
    assert scanner.detect_work_mode("QA Engineer", "South Africa/Bulgaria/Poland/ Spain") == "onsite"
    assert scanner.detect_work_mode("QA Engineer", "Home based - EMEA") == "remote"







