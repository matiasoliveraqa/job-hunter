"""
Regex patterns, country synonym registries, and keyword constants for ATS job scanners.
"""

import re

# Regex patterns to extract minimum required years of experience from job descriptions
EXPERIENCE_PATTERNS = [
    re.compile(
        r"\b(\d{1,2})\s*(?:\+|\s*(?:to|-|–)\s*\d{1,2})?\s*(?:years?|yrs?|años?)\b"
        r"(?:\s+of)?\s+(?:[a-z\-]+\s+){0,4}?(?:experience|experiencia)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:minimum|at\s+least|mínimo|al\s+menos)\s+(?:of\s+)?(\d{1,2})\+?\s*(?:years?|yrs?|años?)"
        r"(?:\s+of\s+(?:[a-z\-]+\s+){0,3}?experience)?",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:experience|experiencia)\s*(?:of|:)?\s*(\d{1,2})\s*(?:\+|\s*(?:to|-|–)\s*\d{1,2})?\s*(?:years?|yrs?|años?)",
        re.IGNORECASE,
    ),
]

# Explicit LATAM / Global keywords that override regional restrictions in location strings
LATAM_OR_GLOBAL_RE = re.compile(
    r"\b("
    r"latam|latin\s+america|latinoam[eé]rica|south\s+america|sudam[eé]rica|suram[eé]rica|"
    r"argentina|bolivia|brazil|brasil|chile|colombia|costa\s+rica|ecuador|el\s+salvador|guatemala|"
    r"honduras|mexico|m\u00e9xico|nicaragua|panama|panam\u00e1|paraguay|peru|per\u00fa|"
    r"dominican\s+republic|rep[uú]blica\s+dominicana|uruguay|venezuela|"
    r"worldwide|global|"
    r"anywhere(?!\s+in\s+(?:the\s+)?(us|u\.s\.|usa|united\s+states|uk|united\s+kingdom|canada|europe|eu|india|apac|brazil|brasil|mexico|m[eé]xico|argentina|colombia))"
    r")\b",
    re.IGNORECASE,
)

# Region-wide LATAM terms (excluding single-country-only postings)
LATAM_REGION_RE = re.compile(
    r"\b(latam|latin\s+america|latinoam[eé]rica|south\s+america|sudam[eé]rica|suram[eé]rica|cono\s+sur)\b",
    re.IGNORECASE,
)

AMERICAS_RE = re.compile(r"\bamericas\b", re.IGNORECASE)
NORTH_AMERICA_ONLY_RE = re.compile(r"\bnorth\s+america\b", re.IGNORECASE)

# Explicitly global remote markers (inspected on location fields, not job titles)
GLOBAL_REMOTE_RE = re.compile(
    r"\b("
    r"worldwide|global|work\s+from\s+anywhere|anywhere\s+in\s+the\s+world|"
    r"international\s+remote|globally\s+distributed"
    r")\b",
    re.IGNORECASE,
)

# Remote filler words stripped when detecting truly unspecified remote locations ("Remote", "Fully Remote", etc.)
REMOTE_FILLER_RE = re.compile(
    r"\b("
    r"remote|remoto|remota|fully|full[\s-]?time|100%?|work|from|home|wfh|telecommute|"
    r"virtual|distributed|flexible|job|role|position|only|friendly|first|location|"
    r"based|home[\s-]?based|anywhere|open|nationwide|countrywide"
    r")\b",
    re.IGNORECASE,
)

# Reject explicit on-site and in-office jobs immediately
ONSITE_RE = re.compile(
    r"\b(onsite|on-site|in[\s-]+office|presencial|office[\s-]+based)\b",
    re.IGNORECASE,
)

# Hybrid jobs are only acceptable if located in the candidate's own city or country
HYBRID_RE = re.compile(
    r"\b(hybrid|híbrido|hibrido)\b",
    re.IGNORECASE,
)

US_STATES_DELIMITED = (
    r",\s*(?-i:(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|"
    r"MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|"
    r"SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC))\b"
)

US_STATE_NAMES = (
    r"alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|"
    r"florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|"
    r"maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|"
    r"nebraska|nevada|new\s+hampshire|new\s+jersey|new\s+mexico|new\s+york|"
    r"north\s+carolina|north\s+dakota|ohio|oklahoma|oregon|pennsylvania|rhode\s+island|"
    r"south\s+carolina|south\s+dakota|tennessee|texas|utah|vermont|virginia|"
    r"washington|west\s+virginia|wisconsin|wyoming|district\s+of\s+columbia"
)

US_VARIANTS = r"(?:united\s+states|usa|us|u\.?\s?s\.?(?:a\.?)?)"

# Non-LATAM country/city/region restrictions in location or title
RESTRICTED_LOCATION_RE = re.compile(
    r"(?:"
    r"\b(?:united\s+states|usa)\b|\bu\.s\.?(?:a\.?)?(?!\w)|"
    rf"^\s*{US_VARIANTS}\s*$|"
    rf"^\s*{US_VARIANTS}\s*[-–,/|\)\]]|"
    rf"[-–,/|\(\[]\s*{US_VARIANTS}\s*(?:[-–,/|\)\]\.]|$)|"
    rf"\b(?:anywhere|everywhere|remote|based|located|resident|nationwide)\s+(?:in|within)\s+(?:the\s+)?{US_VARIANTS}(?!\w)|"
    rf"\b(?:in|within)\s+(?:the\s+)?{US_VARIANTS}(?!\w)|"
    rf"\b(?:us|usa|u\.?\s?s\.?(?:a\.?)?|united\s+states)\s*[-–,/|\s]*\s*(?:remote|only|based|resident|citizens?|nationwide)\b|"
    rf"\b(?:remote\s*[-–,/|\s]+\s*{US_VARIANTS})(?!\w)|"
    r"\bnorth\s+america\b|"
    + US_STATES_DELIMITED + r"|"
    rf"\b(?:{US_STATE_NAMES})\b|"
    r"\b(uk|united\s+kingdom|great\s+britain|england|london|manchester|scotland|wales|"
    r"canada|canad[aá]|toronto|ottawa|montreal|vancouver|calgary|british\s+columbia|ontario|quebec|alberta|"
    r"europe|european\s+union|eu\s+remote|emea|cet|cest|eea|"
    r"germany|deutschland|alemania|berlin|munich|hamburg|frankfurt|"
    r"france|francia|paris|lyon|spain|espa[nñ]a|madrid|barcelona|italy|italia|rome|milan|"
    r"ireland|irlanda|dublin|netherlands|holland|amsterdam|rotterdam|"
    r"belgium|brussels|sweden|stockholm|switzerland|zurich|geneva|denmark|copenhagen|"
    r"poland|warsaw|krakow|portugal|lisbon|porto|greece|athens|"
    r"serbia|belgrade|cyprus|romania|bucharest|bulgaria|sofia|croatia|zagreb|slovakia|slovenia|"
    r"estonia|tallinn|latvia|riga|lithuania|vilnius|luxembourg|malta|iceland|"
    r"ukraine|kyiv|czech|czechia|prague|armenia|yerevan|turkey|istanbul|"
    r"finland|espoo|helsinki|norway|oslo|austria|vienna|hungary|budapest|"
    r"israel|tel\s+aviv|uae|united\s+arab\s+emirates|dubai|abu\s+dhabi|saudi\s+arabia|qatar|egypt|cairo|algeria|morocco|nigeria|kenya|south\s+africa|cape\s+town|johannesburg|"
    r"afghanistan|pakistan|bangladesh|sri\s+lanka|kazakhstan|uzbekistan|"
    r"china|guangdong|beijing|shanghai|shenzhen|hong\s+kong|"
    r"india|ind-remote|bengaluru|bangalore|hyderabad|pune|mumbai|delhi|noida|gurgaon|chennai|"
    r"philippines|manila|apac|vietnam|hanoi|ho\s+chi\s+minh|thailand|bangkok|indonesia|jakarta|"
    r"japan|tokyo|singapore|taiwan|taipei|south\s+korea|korea|seoul|pangyo|malaysia|kuala\s+lumpur|"
    r"australia|sydney|melbourne|brisbane|new\s+zealand|auckland|wellington|"
    r"san\s+francisco|san\s+mateo|santa\s+clara|sunnyvale|irvine|marina\s+del\s+rey|los\s+angeles|los\s+gatos|san\s+diego|palo\s+alto|mountain\s+view|"
    r"dallas|plano|austin|houston|seattle|chicago|atlanta|boston|denver|miami|birmingham|ft\.?\s*knox|philadelphia|phoenix|portland|minneapolis|detroit|charlotte|raleigh|nashville|salt\s+lake\s+city)\b|"
    r",\s*(?-i:(?:UK|GB|CA|DE|FR|ES|IT|NL|PL|PT|IE|SE|CH|NO|DK|FI|BE|AT|CZ|RO|UA|EE|LV|LT|GR|HU|BG|HR|RS|GE|IL|AE|ZA|DZ|AF|IN|CN|JP|KR|SG|PH|AU|NZ|VN|TH|MY|ID|TW|HK))\b"
    r")",
    re.IGNORECASE,
)

# Phrases inside the job description or application form questions that restrict the role to specific residents/citizens
RESIDENCY_RESTRICTION_RE = re.compile(
    r"(?:"
    r"state\s+of\s+residence\s+within\s+the\s+united\s+states|"
    r"which\s+(?:u\.?\s?s\.?\s+)?state\s+(?:do\s+you\s+|are\s+you\s+)?(?:reside|located|live|based)|"
    r"(?:must\s+(?:be\s+)?(?:reside|residing|live|living|located|based)\s+(?:remotely\s+)?(?:in|within))\s+(?:the\s+)?(?:united\s+states|usa|uk|united\s+kingdom|canada|europe|eu|european\s+union|emea|apac|germany|france|spain|australia|brazil|brasil|mexico|m[eé]xico|argentina|colombia|chile|india|north\s+america|\bu\.?\s?s\.?(?!\w))|"
    r"(?:candidates?|applicants?|employees?)\s+(?:who\s+)?(?:must\s+(?:be\s+)?)?(?:reside|residing|live|living|located|based)\s+(?:remotely\s+)?(?:in|within)\s+(?:the\s+)?(?:united\s+states|usa|uk|united\s+kingdom|canada|europe|eu|european\s+union|emea|apac|germany|france|spain|australia|brazil|brasil|mexico|m[eé]xico|argentina|colombia|chile|india|north\s+america|\bu\.?\s?s\.?(?!\w))|"
    r"(?:role|position|job|opportunity)\s+(?:(?:will\s+be|is)\s+(?:located|based)\s+(?:remotely\s+)?(?:in|within)|requires\s+(?:you\s+to\s+be\s+)?(?:located|based|residing|living)\s+(?:in|within)|is\s+(?:only\s+)?open\s+to\s+(?:candidates\s+(?:in|based\s+in|located\s+in)|applicants\s+(?:in|based\s+in|located\s+in))?)\s+(?:the\s+)?(?:united\s+states|usa|uk|united\s+kingdom|canada|europe|eu|european\s+union|emea|apac|australia|brazil|brasil|mexico|m[eé]xico|\bu\.?\s?s\.?(?!\w))|"
    r"only\s+(?:hiring|open\s+to\s+candidates|able\s+to\s+hire|consider(?:ing)?\s+candidates)\b|"
    r"residir\s+(?:en|no)\s+(?:brasil|brazil|m[eé]xico|mexico|argentina|colombia|chile|per[uú]|espa[nñ]a)|"
    r"contrato\s+clt|regime\s+clt|vaga\s+exclusiva\s+para\s+residentes|"
    r"requires?\s+on-site\s+availability|"
    r"required\s+clearance\s*:\s*(?:public\s+trust|secret|active\s+secret|top\s+secret)|"
    r"(?:active\s+)?(?:secret|top\s+secret|ts/sci|security)\s+clearance\s+(?:is\s+)?required|"
    r"\bu\.?\s?s\.?(?!\w)\s+citizenship\s+(?:is\s+)?required|"
    r"\b(?:anywhere|everywhere)\s+in\s+(?:the\s+)?(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w))|"
    r"\b(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w)|canada|uk|united\s+kingdom|eu|europe|emea|apac|australia|india|brazil|brasil|mexico)\s+(?:only|residents?\s+only|based\s+candidates\s+only|citizens?\s+only)\b|"
    r"\b(?:open|available)\s+(?:only\s+to|to)\s+(?:candidates|applicants)\s+(?:based|located|residing)\s+in\s+(?:the\s+)?(?:united\s+states|usa|canada|uk|united\s+kingdom|europe|eu|\bu\.?\s?s\.?(?!\w))|"
    r"\b(?:remote\s+within\s+(?:the\s+)?(?:united\s+states|usa|canada|uk|united\s+kingdom|europe|eu|\bu\.?\s?s\.?(?!\w)))|"
    r"\b(?:remote\s*[-–,/|]\s*(?:anywhere\s+in\s+(?:the\s+)?(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w))|\(?us\s+only\)?))|"
    r"(?:location|workplace)\s*[:\s–-]+\s*(?:anywhere\s+in\s+(?:the\s+)?(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w))|(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w))\s+remote|remote\s*[,–-]\s*(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w)))|"
    r"(?:legally\s+)?(?:authorized|eligible|permitted)\s+to\s+work\s+in\s+(?:the\s+)?(?:united\s+states|usa|canada|uk|united\s+kingdom|european\s+union|australia|\bu\.?\s?s\.?(?!\w))|"
    r"work\s+in\s+the\s+(?:us|u\.s\.|united\s+states)\s+without\s+(?:visa\s+)?sponsorship|"
    r"contingent\s+on\s+(?:us|u\.s\.|united\s+states)\s+work\s+authorization|"
    r"\bu\.?\s?s\.?(?!\w)[-\s]based\s+(?:employees|candidates|applicants|workers|team|only|residents?)|"
    r"\bu\.?\s?s\.?(?!\w)\s+work\s+authorization|"
    r"\bw-?2\s+(?:only|employees?\s+only)\b"
    r")",
    re.IGNORECASE,
)

# Strict form-question residency locks (used when inspecting ATS application questions like Greenhouse ?questions=true)
FORM_RESIDENCY_RESTRICTION_RE = re.compile(
    r"(?:"
    r"state\s+of\s+residence\s+within\s+the\s+united\s+states|"
    r"which\s+(?:u\.?\s?s\.?\s+)?state\s+(?:do\s+you\s+|are\s+you\s+)?(?:reside|located|live|based)|"
    r"(?:confirm|verify)\s+(?:that\s+)?you\s+(?:currently\s+)?(?:reside|live|are\s+located|are\s+based)\s+in\s+(?:the\s+)?(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w))|"
    r"do\s+you\s+(?:currently\s+)?(?:reside|live)\s+in\s+(?:the\s+)?(?:united\s+states|usa|\bu\.?\s?s\.?(?!\w))|"
    r"required\s+clearance\s*:\s*(?:public\s+trust|secret|active\s+secret|top\s+secret)|"
    r"(?:active\s+)?(?:secret|top\s+secret|ts/sci|security)\s+clearance|"
    r"\bu\.?\s?s\.?(?!\w)\s+citizenship\s+(?:is\s+)?required"
    r")",
    re.IGNORECASE,
)

# Explicit cross-border / international remote hiring signals in descriptions.
# Avoids matching generic company boilerplate ('globally distributed team', client 'Deel', 'offshore teams', benefits 'work from anywhere').
CROSS_BORDER_GLOBAL_RE = re.compile(
    r"\b("
    r"worldwide\s+remote|global\s+remote|remote\s+worldwide|remote\s+globally|"
    r"hire\s+globally|hiring\s+globally|hiring\s+internationally|hiring\s+contractors?\s+globally|"
    r"international\s+remote|international\s+contractors?|global\s+contractors?|"
    r"b2b\s+contract(?:ors?)?|employer\s+of\s+record|"
    r"(?:hire|hiring|employed|contracted|paid)\s+(?:via|through|using)\s+(?:an?\s+)?(?:eor|deel|remote\.com|oyster(?:\s*hr)?)"
    r")\b",
    re.IGNORECASE,
)

LATAM_COUNTRIES_LIST = [
    "argentina", "bolivia", "brazil", "brasil", "chile", "colombia", "costa rica", "cuba", "ecuador",
    "el salvador", "guatemala", "honduras", "mexico", "méxico", "nicaragua", "panama", "panamá",
    "paraguay", "peru", "perú", "puerto rico", "dominican republic", "república dominicana",
    "uruguay", "venezuela",
]

LATAM_SINGLE_COUNTRIES_RE = re.compile(
    r"\b(" + "|".join(re.escape(c).replace(r"\ ", r"\s+") for c in LATAM_COUNTRIES_LIST) + r")\b",
    re.IGNORECASE,
)

LATAM_KEYWORDS = [
    "latam", r"latin\s+america", r"latinoam[eé]rica", r"south\s+america", r"sudam[eé]rica"
] + [re.escape(c).replace(r"\ ", r"\s+") for c in LATAM_COUNTRIES_LIST]

LATAM_RE = re.compile(r"\b(" + "|".join(LATAM_KEYWORDS) + r")\b", re.IGNORECASE)

NORTH_AMERICA_RE = re.compile(
    r"\b(united\s+states|usa|u\.s\.?|us|canada|canad[aá]|toronto|vancouver|montreal|ottawa|north\s+america)\b",
    re.IGNORECASE,
)

OTHER_REGIONS_RESTRICTED_RE = re.compile(
    r"(?:\b(uk|united\s+kingdom|great\s+britain|england|london|manchester|scotland|"
    r"europe|european\s+union|eu\s+remote|emea|cet|cest|"
    r"germany|deutschland|alemania|berlin|munich|france|francia|paris|spain|espa[nñ]a|madrid|barcelona|italy|italia|rome|milan|ireland|dublin|"
    r"netherlands|holland|amsterdam|belgium|brussels|sweden|stockholm|switzerland|zurich|geneva|denmark|copenhagen|"
    r"poland|warsaw|portugal|lisbon|porto|greece|athens|serbia|belgrade|cyprus|romania|bucharest|bulgaria|estonia|tallinn|latvia|lithuania|croatia|"
    r"ukraine|kyiv|czech|czechia|prague|armenia|turkey|istanbul|"
    r"finland|espoo|helsinki|norway|oslo|austria|vienna|hungary|budapest|israel|tel\s+aviv|"
    r"uae|dubai|algeria|egypt|morocco|nigeria|kenya|south\s+africa|afghanistan|pakistan|"
    r"china|guangdong|beijing|shanghai|shenzhen|hong\s+kong|"
    r"india|ind-remote|bengaluru|bangalore|hyderabad|pune|mumbai|"
    r"philippines|manila|apac|vietnam|thailand|indonesia|japan|tokyo|singapore|taiwan|south\s+korea|korea|seoul|pangyo|malaysia|kuala\s+lumpur|australia|sydney|melbourne|new\s+zealand|auckland)\b|"
    r",\s*(?-i:(?:UK|GB|DE|FR|ES|IT|NL|PL|PT|IE|SE|CH|NO|DK|FI|BE|AT|CZ|RO|UA|EE|LV|LT|GR|HU|BG|HR|RS|GE|IL|AE|ZA|DZ|AF|IN|CN|JP|KR|SG|PH|AU|NZ|VN|TH|MY|ID|TW|HK))\b)",
    re.IGNORECASE,
)

REGION_PATTERNS = {
    "latam": re.compile(r"\b(latam|latin\s+america|latinoam[eé]rica)\b", re.IGNORECASE),
    "south_america": re.compile(r"\b(south\s+america|sudam[eé]rica|suram[eé]rica|cono\s+sur)\b", re.IGNORECASE),
    "americas": re.compile(r"\bamericas\b", re.IGNORECASE),
    "north_america": re.compile(r"\bnorth\s+america\b", re.IGNORECASE),
    "europe": re.compile(r"\b(europe|european\s+union|eu\s+remote|eea|\beu\b)\b", re.IGNORECASE),
    "emea": re.compile(r"\bemea\b", re.IGNORECASE),
    "apac": re.compile(r"\b(apac|asia[\s-]pacific)\b", re.IGNORECASE),
}

# Upward inheritance map from normalized country name/code -> enclosing regions
SOUTH_AMERICA_KEYS = {
    "ar", "argentina", "buenos aires",
    "bo", "bolivia",
    "br", "brazil", "brasil", "sao paulo", "rio",
    "cl", "chile", "santiago",
    "co", "colombia", "bogota", "bogotá", "medellin", "medellín",
    "ec", "ecuador", "quito",
    "py", "paraguay", "asuncion", "asunción",
    "pe", "peru", "perú", "lima",
    "uy", "uruguay", "montevideo",
    "ve", "venezuela", "caracas",
}

CENTRAL_CARIBBEAN_LATAM_KEYS = {
    "cr", "costa rica",
    "cu", "cuba",
    "do", "dominican republic", "republica dominicana", "república dominicana",
    "sv", "el salvador",
    "gt", "guatemala",
    "hn", "honduras",
    "mx", "mexico", "méxico", "cdmx", "mexico city", "ciudad de mexico", "ciudad de méxico",
    "ni", "nicaragua",
    "pa", "panama", "panamá",
    "pr", "puerto rico",
}

NORTH_AMERICA_KEYS = {
    "us", "usa", "united states", "estados unidos", "eeuu",
    "ca", "canada", "canadá", "toronto", "vancouver", "montreal", "ottawa",
}

EUROPE_KEYS = {
    "de", "germany", "alemania", "deutschland", "berlin", "munich",
    "es", "spain", "espana", "españa", "madrid", "barcelona",
    "gb", "uk", "united kingdom", "reino unido", "great britain", "england", "london",
    "fr", "france", "francia", "paris",
    "it", "italy", "italia", "rome", "milan",
    "nl", "netherlands", "paises bajos", "países bajos", "holland", "amsterdam",
    "pl", "poland", "polonia", "warsaw",
    "pt", "portugal", "lisbon", "porto",
    "ie", "ireland", "irlanda", "dublin",
    "se", "sweden", "suecia", "stockholm",
    "ch", "switzerland", "suiza", "zurich", "geneva",
    "no", "norway", "noruega", "oslo",
    "dk", "denmark", "dinamarca", "copenhagen",
    "fi", "finland", "finlandia", "helsinki",
    "be", "belgium", "belgica", "bélgica", "brussels",
    "at", "austria", "vienna",
    "cz", "czech republic", "republica checa", "república checa", "czechia", "prague",
    "ro", "romania", "rumania", "bucharest",
    "ua", "ukraine", "ucrania", "kyiv",
}

APAC_KEYS = {
    "in", "india", "bengaluru", "bangalore",
    "au", "australia", "sydney", "melbourne",
    "nz", "new zealand", "nueva zelanda", "auckland",
    "jp", "japan", "japon", "japón", "tokyo",
    "kr", "south korea", "corea del sur", "korea", "seoul",
    "sg", "singapore", "singapur",
    "ph", "philippines", "filipinas", "manila",
    "cn", "china", "beijing", "shanghai",
}

EMEA_ONLY_KEYS = {
    "il", "israel", "tel aviv",
    "ae", "united arab emirates", "emiratos arabes unidos", "emiratos árabes unidos", "uae", "dubai",
    "za", "south africa", "sudafrica", "sudáfrica", "cape town", "johannesburg",
}

COUNTRY_SYNONYMS = {
    "de": ["alemania", "germany", "deutschland", "berlin", "munich"],
    "alemania": ["alemania", "germany", "deutschland", "berlin", "munich"],
    "germany": ["alemania", "germany", "deutschland", "berlin", "munich"],
    "jp": ["japon", "japón", "japan", "tokyo"],
    "japon": ["japon", "japón", "japan", "tokyo"],
    "japón": ["japon", "japón", "japan", "tokyo"],
    "japan": ["japon", "japón", "japan", "tokyo"],
    "es": ["españa", "espana", "spain", "madrid", "barcelona"],
    "espana": ["españa", "espana", "spain", "madrid", "barcelona"],
    "españa": ["españa", "espana", "spain", "madrid", "barcelona"],
    "spain": ["españa", "espana", "spain", "madrid", "barcelona"],
    "us": ["estados unidos", "united states", "usa", "us"],
    "estados unidos": ["estados unidos", "united states", "usa", "us"],
    "united states": ["estados unidos", "united states", "usa", "us"],
    "gb": ["reino unido", "united kingdom", "uk", "great britain", "england", "london"],
    "uk": ["reino unido", "united kingdom", "uk", "great britain", "england", "london"],
    "reino unido": ["reino unido", "united kingdom", "uk", "great britain", "england", "london"],
    "united kingdom": ["reino unido", "united kingdom", "uk", "great britain", "england", "london"],
    "nl": ["paises bajos", "países bajos", "netherlands", "holland", "amsterdam"],
    "paises bajos": ["paises bajos", "países bajos", "netherlands", "holland", "amsterdam"],
    "países bajos": ["paises bajos", "países bajos", "netherlands", "holland", "amsterdam"],
    "netherlands": ["paises bajos", "países bajos", "netherlands", "holland", "amsterdam"],
    "br": ["brasil", "brazil", "sao paulo", "são paulo", "rio"],
    "brasil": ["brasil", "brazil", "sao paulo", "são paulo", "rio"],
    "brazil": ["brasil", "brazil", "sao paulo", "são paulo", "rio"],
    "mx": ["mexico", "méxico", "cdmx", "mexico city"],
    "mexico": ["mexico", "méxico", "cdmx", "mexico city"],
    "méxico": ["mexico", "méxico", "cdmx", "mexico city"],
    "ca": ["canada", "canadá", "toronto", "vancouver", "montreal"],
    "canada": ["canada", "canadá", "toronto", "vancouver", "montreal"],
    "canadá": ["canada", "canadá", "toronto", "vancouver", "montreal"],
    "it": ["italia", "italy", "rome", "milan"],
    "italia": ["italia", "italy", "rome", "milan"],
    "italy": ["italia", "italy", "rome", "milan"],
    "fr": ["francia", "france", "paris"],
    "francia": ["francia", "france", "paris"],
    "france": ["francia", "france", "paris"],
    "se": ["suecia", "sweden", "stockholm"],
    "suecia": ["suecia", "sweden", "stockholm"],
    "sweden": ["suecia", "sweden", "stockholm"],
    "ch": ["suiza", "switzerland", "zurich", "geneva"],
    "suiza": ["suiza", "switzerland", "zurich", "geneva"],
    "switzerland": ["suiza", "switzerland", "zurich", "geneva"],
    "ie": ["irlanda", "ireland", "dublin"],
    "irlanda": ["irlanda", "ireland", "dublin"],
    "ireland": ["irlanda", "ireland", "dublin"],
    "pl": ["polonia", "poland", "warsaw"],
    "polonia": ["polonia", "poland", "warsaw"],
    "poland": ["polonia", "poland", "warsaw"],
    "pt": ["portugal", "lisbon", "porto"],
    "portugal": ["portugal", "lisbon", "porto"],
    "no": ["noruega", "norway", "oslo"],
    "noruega": ["noruega", "norway", "oslo"],
    "norway": ["noruega", "norway", "oslo"],
    "dk": ["dinamarca", "denmark", "copenhagen"],
    "dinamarca": ["dinamarca", "denmark", "copenhagen"],
    "denmark": ["dinamarca", "denmark", "copenhagen"],
    "fi": ["finlandia", "finland", "helsinki"],
    "finlandia": ["finlandia", "finland", "helsinki"],
    "finland": ["finlandia", "finland", "helsinki"],
    "be": ["bélgica", "belgica", "belgium", "brussels"],
    "belgica": ["bélgica", "belgica", "belgium", "brussels"],
    "bélgica": ["bélgica", "belgica", "belgium", "brussels"],
    "belgium": ["bélgica", "belgica", "belgium", "brussels"],
    "at": ["austria", "vienna"],
    "austria": ["austria", "vienna"],
    "cz": ["república checa", "republica checa", "czech republic", "czechia", "prague"],
    "republica checa": ["república checa", "republica checa", "czech republic", "czechia", "prague"],
    "república checa": ["república checa", "republica checa", "czech republic", "czechia", "prague"],
    "czech republic": ["república checa", "republica checa", "czech republic", "czechia", "prague"],
    "kr": ["corea del sur", "south korea", "korea", "seoul"],
    "corea del sur": ["corea del sur", "south korea", "korea", "seoul"],
    "south korea": ["corea del sur", "south korea", "korea", "seoul"],
    "ae": ["emiratos árabes unidos", "emiratos arabes unidos", "united arab emirates", "uae", "dubai", "abu dhabi"],
    "emiratos arabes unidos": ["emiratos árabes unidos", "emiratos arabes unidos", "united arab emirates", "uae", "dubai", "abu dhabi"],
    "emiratos árabes unidos": ["emiratos árabes unidos", "emiratos arabes unidos", "united arab emirates", "uae", "dubai", "abu dhabi"],
    "united arab emirates": ["emiratos árabes unidos", "emiratos arabes unidos", "united arab emirates", "uae", "dubai", "abu dhabi"],
    "nz": ["nueva zelanda", "new zealand", "auckland"],
    "nueva zelanda": ["nueva zelanda", "new zealand", "auckland"],
    "new zealand": ["nueva zelanda", "new zealand", "auckland"],
    "za": ["sudáfrica", "sudafrica", "south africa", "cape town", "johannesburg"],
    "sudafrica": ["sudáfrica", "sudafrica", "south africa", "cape town", "johannesburg"],
    "sudáfrica": ["sudáfrica", "sudafrica", "south africa", "cape town", "johannesburg"],
    "south africa": ["sudáfrica", "sudafrica", "south africa", "cape town", "johannesburg"],
    "sg": ["singapur", "singapore"],
    "singapur": ["singapur", "singapore"],
    "singapore": ["singapur", "singapore"],
    "ph": ["filipinas", "philippines", "manila"],
    "filipinas": ["filipinas", "philippines", "manila"],
    "philippines": ["filipinas", "philippines", "manila"],
    "ua": ["ucrania", "ukraine", "kyiv"],
    "ucrania": ["ucrania", "ukraine", "kyiv"],
    "ukraine": ["ucrania", "ukraine", "kyiv"],
    "pe": ["perú", "peru", "lima"],
    "peru": ["perú", "peru", "lima"],
    "perú": ["perú", "peru", "lima"],
    "uy": ["uruguay", "montevideo"],
    "uruguay": ["uruguay", "montevideo"],
    "ar": ["argentina", "buenos aires"],
    "argentina": ["argentina", "buenos aires"],
    "cl": ["chile", "santiago"],
    "chile": ["chile", "santiago"],
    "co": ["colombia", "bogota", "bogotá", "medellin", "medellín"],
    "colombia": ["colombia", "bogota", "bogotá", "medellin", "medellín"],
    "bo": ["bolivia"],
    "cr": ["costa rica"],
    "cu": ["cuba"],
    "do": ["dominican republic", "república dominicana", "republica dominicana"],
    "ec": ["ecuador"],
    "sv": ["el salvador"],
    "gt": ["guatemala"],
    "hn": ["honduras"],
    "ni": ["nicaragua"],
    "pa": ["panama", "panamá"],
    "py": ["paraguay"],
    "pr": ["puerto rico"],
    "ve": ["venezuela"],
    "au": ["australia", "sydney", "melbourne"],
    "in": ["india", "bengaluru", "bangalore"],
    "il": ["israel", "tel aviv"],
    "cn": ["china", "beijing", "shanghai"],
    "ro": ["romania", "rumania", "bucharest"],
}

# Whole-word acronym and role phrase expansions (matched strictly on complete tag keys)
ROLE_ACRONYM_MAP = {
    "qa": re.compile(r"\b(qa|quality\s+assurance)\b", re.IGNORECASE),
    "quality assurance": re.compile(r"\b(qa|quality\s+assurance)\b", re.IGNORECASE),
    "qc": re.compile(r"\b(qc|quality\s+control)\b", re.IGNORECASE),
    "quality control": re.compile(r"\b(qc|quality\s+control)\b", re.IGNORECASE),
    "qe": re.compile(r"\b(qe|quality\s+(?:assurance\s+)?engineer(?:s|ing)?)\b", re.IGNORECASE),
    "quality engineer": re.compile(r"\b(qe|quality\s+(?:assurance\s+)?engineer(?:s|ing)?)\b", re.IGNORECASE),
    "quality engineering": re.compile(r"\b(qe|quality\s+(?:assurance\s+)?engineer(?:s|ing)?)\b", re.IGNORECASE),
    "qia": re.compile(r"\b(qia|quality\s+(?:ai|ia)|(?:ai|ia)\s+(?:qa|quality))\b", re.IGNORECASE),
    "quality ai": re.compile(r"\b(qia|quality\s+(?:ai|ia)|(?:ai|ia)\s+(?:qa|quality))\b", re.IGNORECASE),
    "quality ia": re.compile(r"\b(qia|quality\s+(?:ai|ia)|(?:ai|ia)\s+(?:qa|quality))\b", re.IGNORECASE),
    "ai qa": re.compile(r"\b(qia|quality\s+(?:ai|ia)|(?:ai|ia)\s+(?:qa|quality))\b", re.IGNORECASE),
    "sdet": re.compile(r"\b(sdet|software\s+(?:development\s+)?engineer\s+in\s+test)\b", re.IGNORECASE),
    "software engineer in test": re.compile(r"\b(sdet|software\s+(?:development\s+)?engineer\s+in\s+test)\b", re.IGNORECASE),
    "software development engineer in test": re.compile(r"\b(sdet|software\s+(?:development\s+)?engineer\s+in\s+test)\b", re.IGNORECASE),
    "qa automation": re.compile(
        r"\b(?:qa|quality\s+assurance)\b.*?\b(?:automation|automated)\b|"
        r"\b(?:automation|automated)\b.*?\b(?:qa|quality\s+assurance)\b",
        re.IGNORECASE,
    ),
    "qa automation engineer": re.compile(
        r"\b(?:qa|quality\s+assurance)\b.*?\b(?:automation|automated)\b|"
        r"\b(?:automation|automated)\b.*?\b(?:qa|quality\s+assurance)\b",
        re.IGNORECASE,
    ),
    "qa analyst": re.compile(
        r"\b(?:qa|quality\s+assurance)\s+(?:[a-z/]+\s+){0,2}?analysts?\b|"
        r"\banalysts?\s+(?:of\s+)?(?:qa|quality\s+assurance)\b",
        re.IGNORECASE,
    ),
    "test engineer": re.compile(
        r"\b(?:software\s+|qa\s+|automation\s+)?test(?:ing)?\s+(?:automation\s+)?engineers?\b|"
        r"\bengineers?\s+in\s+test\b",
        re.IGNORECASE,
    ),
    "automation engineer": re.compile(
        r"\b(?:qa|test|testing|software|quality)\s+(?:[a-z/]+\s+){0,2}?automation\s+(?:engineers?|specialists?|leads?|architects?|developers?)\b|"
        r"\bautomation\s+(?:qa|test|testing|software|quality)\s+(?:engineers?|specialists?|leads?|architects?|developers?)\b|"
        r"\bautomation\s+engineers?\b",
        re.IGNORECASE,
    ),
    "software tester": re.compile(
        r"\b(?:software|manual|qa|web|mobile|game|automation|functional)\s+testers?\b|\btesters?\b",
        re.IGNORECASE,
    ),
    "test": re.compile(r"\btests?\b", re.IGNORECASE),
    "tester": re.compile(r"\btesters?\b", re.IGNORECASE),
    "testing": re.compile(r"\btesting\b", re.IGNORECASE),
    "automation": re.compile(r"\b(automation|automated)\b", re.IGNORECASE),
    "quality": re.compile(r"\bquality\b", re.IGNORECASE),
}

# Modifiers ignored only when matching multi-word custom role phrases that still keep >= 2 core terms
OPTIONAL_ROLE_MODIFIERS = {
    "senior", "sr", "junior", "jr", "mid", "lead", "staff", "principal",
    "in", "and", "of", "for", "to", "ii", "iii", "iv", "level", "associate",
}

GENERIC_ROLE_WORDS = {
    "engineer", "engineering", "senior", "sr", "junior", "jr", "lead", "staff",
    "principal", "manager", "analyst", "specialist", "developer", "software",
    "architect", "intern", "director", "vp", "head", "in", "and", "of", "for",
    "to", "ii", "iii", "iv", "mid", "tech", "level", "team", "group", "associate",
    "consultant", "expert",
}

# ---- Industry / Area Filter Constants (Software / IT vs. Non-IT domains) ----

# Titles that unambiguously belong to Software / IT
UNAMBIGUOUS_IT_TITLE_RE = re.compile(
    r"\b("
    r"sdet|software\s+(?:development\s+)?engineer\s+in\s+test|"
    r"qa\s+automation|automation\s+qa|test\s+automation|"
    r"software\s+testers?|software\s+qa|software\s+quality|software\s+test(?:ing)?|"
    r"web\s+qa|mobile\s+qa|app\s+qa|game\s+qa|qa\s+software|"
    r"software\s+engineers?|software\s+developers?|web\s+developers?|mobile\s+developers?|"
    r"frontend|front-end|backend|back-end|full[\s-]?stack|devops|sre|site\s+reliability|"
    r"cloud\s+engineers?|platform\s+engineers?|data\s+engineers?|cybersecurity|infosec|"
    r"playwright|selenium|cypress"
    r")\b",
    re.IGNORECASE,
)

# ATS department names that strongly indicate Software / IT
IT_DEPARTMENT_RE = re.compile(
    r"\b("
    r"engineering|software|technology|tech|product|r&d|research\s*(?:&|and)\s*development|"
    r"platform|infrastructure|developers?|information\s+technology|cybersecurity|"
    r"data\s+engineering|cloud|digital\s+product|quality\s+engineering"
    r")\b",
    re.IGNORECASE,
)

# Non-IT industries/roles in title or ATS department
NON_IT_TITLE_OR_DEPT_RE = re.compile(
    r"\b("
    # Healthcare / Clinical / Pharma / Biotech
    r"clinical|rn/np|\brn\b|\bnp\b|nurse|nursing|physician|doctor|outpatient|psychotherapy|"
    r"behavioral\s+health|patient\s+care|pharmacy|pharmacist|therapist|testosterone|"
    r"dea\s+registered|\bcqa\b|\bgcp\b|\bglp\b|pharmacovigilance|regulatory\s+affairs|"
    r"biologics|biopharma|\bcmc\b|wet\s+lab|lab\s+technician|laboratory|histology|pathology|"
    r"radiology|dental|veterinary|hospital\s+operations|medical\s+clinic|medical\s+affairs|"
    # Civil / Construction / Industrial / Hardware / Manufacturing
    r"construction|civil\s+engineer(?:ing)?|geotechnical|structural\s+engineer(?:ing)?|"
    r"concrete|asphalt|soils?|materials?\s+testing|field\s+inspector|field\s+technician|"
    r"field\s+operations|building\s+inspector|safety\s+manager|ehs|hvac|plumbing|welding|\bcnc\b|machinist|"
    r"foundry|metallurgy|mining|oil\s*(?:&|and)\s*gas|petroleum|refinery|chemical\s+plant|"
    r"manufacturing(?:\s+plant)?|production\s+line|assembly\s+line|shop\s+floor|"
    r"plant\s+quality|factory|warehouse|forklift|supply\s+chain|packaging|"
    r"\bplc\b|\bscada\b|\bhil\s+test\b|electrical\s+technician|mechanical\s+engineer(?:ing)?|"
    r"industrial\s+engineer(?:ing)?|environmental\s+sampling|water\s+treatment|wastewater|"
    # Food / Agriculture / Cosmetics
    r"food\s+safety|food\s+quality|food\s+science|food\s+manufacturing|haccp|\bsqf\b|"
    r"fsma|usda|dairy|poultry|bakery|beverage|brewery|winery|culinary|kitchen|"
    r"agriculture|agronomy|cosmetics|"
    # Non-tech Business / Call Center / Finance Compliance / Data Rating
    r"call\s+center|contact\s+center|call\s+quality|call\s+monitoring|"
    r"customer\s+service\s+quality|customer\s+support\s+quality|customer\s+success|"
    r"mortgage|underwriting|accounting|loan\s+quality|financial\s+crimes?|fcc\s+monitoring|"
    r"bsa/aml|\baml\b|sanctions|kyc\s+quality|claims\s+quality|billing\s+quality|"
    r"content\s+moderation|linguistic\s+quality|translation\s+quality|"
    r"quality\s+evaluator|data\s+rater"
    r")\b",
    re.IGNORECASE,
)

# Strong non-IT domain terms in job descriptions
NON_IT_BODY_RE = re.compile(
    r"\b("
    r"haccp|food\s+safety|food\s+manufacturing|\bc?gmp\b|fda\s+21\s+cfr|"
    r"clinical\s+trials?|patient\s+care|outpatient\s+psychotherapy|wet\s+lab|"
    r"concrete\s+testing|soil\s+compaction|asphalt|geotechnical|construction\s+site|"
    r"materials?\s+testing\s+technician|osha\s+compliance|plc\s+programming|\bscada\b|"
    r"ladder\s+logic|cnc\s+machin|production\s+floor|manufacturing\s+line|"
    r"assembly\s+line|packaging\s+line|dea\s+registered|testosterone\s+replacement|"
    r"call\s+center\s+quality|call\s+calibration|mortgage\s+underwriting"
    r")\b",
    re.IGNORECASE,
)

# Positive software / IT vocabulary in job descriptions
IT_BODY_SIGNAL_PATTERNS = [
    ("software", re.compile(r"\bsoftware\b", re.IGNORECASE)),
    ("web_mobile", re.compile(r"\b(web\s+app(?:lication)?s?|mobile\s+app(?:lication)?s?|ios|android|web\s+platforms?|browser)\b", re.IGNORECASE)),
    ("api", re.compile(r"\b(rest\s*api|graphql|apis?|http|json|endpoints?|microservices?)\b", re.IGNORECASE)),
    ("saas", re.compile(r"\bsaas\b", re.IGNORECASE)),
    ("stack_arch", re.compile(r"\b(frontend|front-end|backend|back-end|full[\s-]?stack|devops|sdlc)\b", re.IGNORECASE)),
    ("cicd_git", re.compile(r"\b(ci/cd|github|gitlab|bitbucket|\bgit\b|pull\s+requests?|code\s+review|deployments?)\b", re.IGNORECASE)),
    ("db_sql", re.compile(r"\b(sql|mysql|postgres(?:ql)?|mongodb|nosql|databases?)\b", re.IGNORECASE)),
    ("qa_tools", re.compile(r"\b(playwright|selenium|cypress|appium|webdriver|postman|soapui|jmeter|k6|browserstack|testrail|allure|xray)\b", re.IGNORECASE)),
    ("qa_process", re.compile(r"\b(jira|bug\s+track(?:ing|ers?)|bug\s+reports?|regression\s+test(?:ing|s)?|integration\s+test(?:ing|s)?|unit\s+test(?:ing|s)?|end-to-end|\be2e\b|automated\s+test(?:ing|s)?|test\s+automation|staging\s+environment|test\s+cases?|test\s+plans?|defect\s+tracking)\b", re.IGNORECASE)),
    ("agile", re.compile(r"\b(sprints?|scrum|agile\s+(?:team|development|methodology|environment)|release\s+cycles?)\b", re.IGNORECASE)),
    ("cloud", re.compile(r"\b(docker|kubernetes|\baws\b|\bgcp\b|azure|cloud\s+infrastructure)\b", re.IGNORECASE)),
    ("languages", re.compile(r"(?<!\w)(?:typescript|javascript|python|java|golang|c#|c\+\+|\.net|react|vue|angular|node\.js|html|css)(?!\w)", re.IGNORECASE)),
    ("sdet_qa", re.compile(r"\b(sdet|qa\s+automation|software\s+engineering|engineering\s+team)\b", re.IGNORECASE)),
]
