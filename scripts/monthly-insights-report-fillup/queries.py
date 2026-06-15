"""Query definitions + workbook layout for the Monthly Insights Report fillup skill.

Aligned with the data-team-monthly-fillup conventions:

  * Canonical cohort = BASE_MUST (companyStatus live + non-empty businessName)
    + BASE_MUST_NOT (dormant SIC codes excluded across all 4 nested
    sicCode07 slots). Applied to EVERY cohort.
  * Region breakdowns aggregate the nested RegAddress_Modified.region.keyword.
  * Industry breakdowns DO NOT map the primary SIC code. They count, per UK
    SIC 2007 section, the companies whose nested Industries.SicIndustry_1..4
    name matches the section (a `should` across the 4 slots). A company with
    SICs in multiple sections is therefore counted in each — exactly as the
    data team's published report does. This is implemented as a single
    `filters` aggregation (one anonymous filter per section, in A..U order).

`populate.py` imports: QUERY_TEMPLATES, render, sic_to_section,
LABEL_TO_SECTION, normalise_region, WORKBOOK_LAYOUT, SIC_SECTION_LETTERS.
"""

import copy

# ---------------------------------------------------------------------------
# Canonical "live company" cohort — used by EVERY cohort query
# ---------------------------------------------------------------------------
_DORMANT_SICS = ["99999", "74990", "7499", "9999"]

# Live status + non-empty name -> goes in `must`
BASE_MUST = [
    {"term": {"companyStatus.keyword": "live"}},
    {"bool": {"must_not": [{"match": {"businessName.keyword": ""}}]}},
]

# Dormant SIC exclusion (4 nested sicCode07 slots) -> goes in `must_not`
BASE_MUST_NOT = [
    {"nested": {"path": "sicCode07", "query": {"terms": {f"sicCode07.SicNumber_{i}": _DORMANT_SICS}}}}
    for i in range(1, 5)
]

# Registration-date clause matching the data-team canonical query
# (strictly greater-than the 1st, through end of month; boosted, no format).
REG_DATE_CLAUSE = {"range": {"companyRegistrationDate": {
    "gt": "{date_from}", "lte": "{date_to}", "boost": 2}}}


# ---------------------------------------------------------------------------
# Region aggregation (nested RegAddress_Modified.region)
# ---------------------------------------------------------------------------
REGION_AGG = {
    "by_region": {
        "nested": {"path": "RegAddress_Modified"},
        "aggs": {"regions": {"terms": {"field": "RegAddress_Modified.region.keyword", "size": 40}}},
    }
}


# ---------------------------------------------------------------------------
# UK SIC 2007 sections — letter + canonical industry-name string as stored
# in Industries.SicIndustry_*.keyword (verified against the live index).
# ---------------------------------------------------------------------------
SIC_SECTION_LETTERS = list("ABCDEFGHIJKLMNOPQRSTU")  # 21 sections

SIC_INDUSTRY_NAMES = [
    "agriculture forestry and fishing",                                              # A
    "mining and quarrying",                                                          # B
    "manufacturing",                                                                 # C
    "electricity, gas, steam and air conditioning supply",                           # D
    "water supply, sewerage, waste management and remediation activities",           # E
    "construction",                                                                  # F
    "wholesale and retail trade; repair of motor vehicles and motorcycles",          # G
    "transportation and storage",                                                    # H
    "accommodation and food service activities",                                     # I
    "information and communication",                                                 # J
    "financial and insurance activities",                                            # K
    "real estate activities",                                                        # L
    "professional, scientific and technical activities",                             # M
    "administrative and support service activities",                                 # N
    "public administration and defence; compulsory social security",                # O
    "education",                                                                     # P
    "human health and social work activities",                                       # Q
    "arts, entertainment and recreation",                                            # R
    "other service activities",                                                      # S
    "activities of households as employers; undifferentiated goods- and services-producing activities of households for own use",  # T
    "activities of extraterritorial organisations and bodies",                       # U
]


def _industry_filter(name):
    """A company matches a section if ANY of its 4 nested SIC industry slots
    equals the section's industry name (data-team reference query shape)."""
    return {
        "nested": {
            "path": "Industries",
            "query": {"bool": {"minimum_should_match": 1, "should": [
                {"terms": {f"Industries.SicIndustry_{i}.keyword": [name]}} for i in range(1, 5)
            ]}},
        }
    }


# `filters` aggregation: one anonymous bucket per section, in A..U order.
# Buckets come back in the same order, so populate maps index -> letter via
# SIC_SECTION_LETTERS. (Keyed filters break the MCP response formatter, so we
# use the ordered anonymous-array form.)
SECTION_AGG = {
    "by_section": {"filters": {"filters": [_industry_filter(n) for n in SIC_INDUSTRY_NAMES]}}
}


# ---------------------------------------------------------------------------
# Live cohort query templates
# ---------------------------------------------------------------------------
QUERY_TEMPLATES = {
    "incorporations": {
        "label": "Companies Incorporated {month}",
        "extract": "total_hits",
        "dsl_template": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": {"must": BASE_MUST + [REG_DATE_CLAUSE], "must_not": BASE_MUST_NOT}},
            "aggs": {**REGION_AGG, **SECTION_AGG},
        },
    },
    "charges": {
        "label": "Charges Registered {month}",
        "extract": "total_hits",
        "dsl_template": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": {"must": BASE_MUST + [
                {"nested": {"path": "mortgagesObj", "query": {"range": {
                    "mortgagesObj.regDate": {
                        "gte": "{date_from}", "lte": "{date_to}", "boost": 2}}}}}
            ], "must_not": BASE_MUST_NOT}},
            "aggs": {**REGION_AGG},
        },
    },
    "ccjs": {
        "label": "CCJs Filed {month}",
        "extract": "total_hits",
        "dsl_template": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": {"must": BASE_MUST + [
                {"nested": {"path": "ccjDetails", "query": {"bool": {"must": [
                    {"terms": {"ccjDetails.ccjStatus.keyword": ["new judgment", "set aside", "satisfied"]}},
                    {"range": {"ccjDetails.ccjDate": {
                        "gte": "{date_from}", "lte": "{date_to}", "format": "dd/MM/yyyy"}}},
                ]}}}}
            ], "must_not": BASE_MUST_NOT}},
            "aggs": {**REGION_AGG},
        },
    },
    "female_owned": {
        "label": "Female-Owned Incorporations {month}",
        "extract": "total_hits",
        "dsl_template": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": {"must": BASE_MUST + [
                {"term": {"industryTagList.keyword": "female owned"}},
                REG_DATE_CLAUSE,
            ], "must_not": BASE_MUST_NOT}},
            "aggs": {**REGION_AGG, **SECTION_AGG},
        },
    },
}


def render(dsl_template, date_from, date_to, label):
    """Deep-substitute {date_from}/{date_to}/{month} placeholders in a DSL dict."""
    def sub(v):
        if isinstance(v, str):
            return (v.replace("{date_from}", date_from)
                     .replace("{date_to}", date_to)
                     .replace("{month}", label))
        if isinstance(v, list):
            return [sub(x) for x in v]
        if isinstance(v, dict):
            return {k: sub(x) for k, x in v.items()}
        return v
    return sub(copy.deepcopy(dsl_template))


# ---------------------------------------------------------------------------
# (Legacy) 5-digit SIC -> section letter. No longer used for the industry
# tables (we count via Industries.SicIndustry names instead), kept only so
# older results.json files with a `by_sic` block still populate.
# ---------------------------------------------------------------------------
PLACEHOLDER_SICS = {"99999", "74990", "7499", "9999", "98000", "98100", "98200", "99000", ""}
_DIVISION_RANGES = [
    (1, 3, "A"), (5, 9, "B"), (10, 33, "C"), (35, 35, "D"), (36, 39, "E"),
    (41, 43, "F"), (45, 47, "G"), (49, 53, "H"), (55, 56, "I"), (58, 63, "J"),
    (64, 66, "K"), (68, 68, "L"), (69, 75, "M"), (77, 82, "N"), (84, 84, "O"),
    (85, 85, "P"), (86, 88, "Q"), (90, 93, "R"), (94, 96, "S"), (97, 98, "T"),
    (99, 99, "U"),
]


def sic_to_section(sic):
    if sic is None:
        return None
    s = str(sic).strip()
    if s in PLACEHOLDER_SICS or not s[:2].isdigit():
        return None
    div = int(s[:2])
    for lo, hi, sec in _DIVISION_RANGES:
        if lo <= div <= hi:
            return sec
    return None


# ---------------------------------------------------------------------------
# Workbook industry label (lower-cased) -> SIC section letter
# ---------------------------------------------------------------------------
LABEL_TO_SECTION = {
    "agriculture forestry and fishing": "A",
    "mining and quarrying": "B",
    "manufacturing": "C",
    "electricity, gas, steam and air conditioning supply": "D",
    "water supply, sewerage, waste management and remediation activities": "E",
    "construction": "F",
    "wholesale and retail trade": "G",
    "transportation and storage": "H",
    "accommodation and food service activities": "I",
    "information and communication": "J",
    "financial and insurance activities": "K",
    "real estate activities": "L",
    "professional, scientific and technical activities": "M",
    "administrative and support service activities": "N",
    "public administration and defence; compulsory social security": "O",
    "education": "P",
    "human health and social work activities": "Q",
    "arts, entertainment and recreation": "R",
    "other service activities": "S",
    "activities of households as employers": "T",
    "activities of households as employers; undifferentiated goods- and services-producing activities of households for own use": "T",
    "activities of extraterritorial organisations and bodies": "U",
    "not specified": "Not Specified",
}


# ---------------------------------------------------------------------------
# Region label normaliser — workbook label -> aggregation key
# ---------------------------------------------------------------------------
_REGION_FIXUPS = {
    "west midland": "west midlands",
    "east midland": "east midlands",
}


def normalise_region(label):
    if not label or not isinstance(label, str):
        return None
    key = " ".join(label.strip().lower().split())
    return _REGION_FIXUPS.get(key, key)


# ---------------------------------------------------------------------------
# Workbook cell layout (1-based rows; openpyxl)
# ---------------------------------------------------------------------------
WORKBOOK_LAYOUT = {
    "incorporations": {"total_row": 8, "region_rows": (16, 27)},
    "industry_incorporations": {"rows": (94, 115)},
    "charges": {"total_row": 34, "region_rows": (42, 53)},
    "ccjs": {"total_row": 60, "region_rows": (68, 79)},
    "dissolutions": {"total_row": 86},
    "female_owned": {"total_row": 123, "industry_rows": (129, 149), "region_rows": (153, 164)},
}
