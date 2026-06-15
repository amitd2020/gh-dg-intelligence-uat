"""Query templates and mappings for the Gender Index monthly report skill.

Everything in this file is meant to be edited by the user. The orchestrator
(`populate.py`) imports these constants and uses them — it does not define any
queries of its own.

Two things you'll typically want to tweak:

1. RUN_MALE_BREAKDOWNS — set to True to also fill the Male-Owned breakdown
   columns (cols F-G in each breakdown table).
2. WORKBOOK_LAYOUT — if the template's row layout ever changes, update the row
   ranges here rather than touching populate.py.

Male-Owned is fixed to the `founded_by = male` ownership flag (see
MALE_OWNED_MUST below); the skill no longer asks the user to choose a
director-based definition.
"""

# ---------------------------------------------------------------------------
# Cohort filters
# ---------------------------------------------------------------------------

LIVE_FILTER_MUST = [
    {"term": {"companyStatus.keyword": "live"}}
]

# Exclude blank business names — same convention as the data-team-monthly
# skill's BASE_MUST. Expressed as a bool/must_not on an empty-string match.
EMPTY_NAME_EXCLUSION = [
    {"bool": {"must_not": [{"match": {"businessName.keyword": ""}}]}}
]

# Canonical cohort base, mirroring data-team-monthly-fillup's BASE_MUST:
#   1. companyStatus = "live"
#   2. businessName != ""
BASE_MUST = LIVE_FILTER_MUST + EMPTY_NAME_EXCLUSION

DORMANT_EXCLUSION = [
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"]}}}},
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"]}}}},
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"]}}}},
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"]}}}},
]

FEMALE_OWNED_MUST = BASE_MUST + [
    {"match": {"industryTagList.keyword": "female owned"}}
]


# ---------------------------------------------------------------------------
# Male-Owned definition
# ---------------------------------------------------------------------------
#
# Male-Owned is the `founded_by` ownership flag = male, exactly mirroring the
# Female-Owned cohort (a single ownership filter on top of BASE_MUST). This is
# fixed — the skill no longer asks the user to pick a director-based variant.

MALE_OWNED_MUST = BASE_MUST + [
    {"match": {"founded_by.keyword": "male"}}
]

# Kept as a dict (single entry) so populate.py's lookup still works. There is
# only one definition now; there is nothing for the user to choose.
MALE_OWNED_DEFINITIONS = {
    "founded_by_male": {
        "label": "Founded-by flag = male (ownership tag)",
        "must": MALE_OWNED_MUST,
        "must_not": DORMANT_EXCLUSION,
    },
}

# The only male definition. Not user-configurable.
DEFAULT_MALE_DEFINITION = "founded_by_male"

# Fill the Male-Owned breakdown tables (cols F-G) by default. The male
# breakdown uses the SAME aggregations as the female side, only swapping the
# cohort filter to `founded_by = male`, so region/risk/SIC/turnover are
# directly comparable between the two tables.
RUN_MALE_BREAKDOWNS = True


# ---------------------------------------------------------------------------
# Industry sections (UK SIC 2007 section letter -> Industries.SicIndustry label)
# ---------------------------------------------------------------------------
# The workbook industry tables (rows 12-32) are keyed by section letter. The
# index stores the section NAME in the nested `Industries` object across up to
# four slots (SicIndustry_1..4). A company belongs to a section if ANY slot
# matches — exactly the semantics of the supplied "correct" query. We therefore
# count companies per section with a `filters` aggregation (one filter per
# section), which counts each company at most once per section.
#
# Label strings below are the exact values stored in the index (verified by a
# terms aggregation on Industries.SicIndustry_1.keyword).

INDUSTRY_SECTIONS = {
    "A": "agriculture forestry and fishing",
    "B": "mining and quarrying",
    "C": "manufacturing",
    "D": "electricity, gas, steam and air conditioning supply",
    "E": "water supply, sewerage, waste management and remediation activities",
    "F": "construction",
    "G": "wholesale and retail trade; repair of motor vehicles and motorcycles",
    "H": "transportation and storage",
    "I": "accommodation and food service activities",
    "J": "information and communication",
    "K": "financial and insurance activities",
    "L": "real estate activities",
    "M": "professional, scientific and technical activities",
    "N": "administrative and support service activities",
    "O": "public administration and defence; compulsory social security",
    "P": "education",
    "Q": "human health and social work activities",
    "R": "arts, entertainment and recreation",
    "S": "other service activities",
    "T": ("activities of households as employers; undifferentiated goods- "
          "and services-producing activities of households for own use"),
    "U": "activities of extraterritorial organisations and bodies",
}


def _industry_section_filter(section_name):
    """Industry-section filter that mirrors the DataGardener website query.

    Wraps the real `Industries` nested filter inside a `bool.should` that also
    contains placeholder branches for `sicCode_2`, `sicCode_3`, `sicCode_4`
    and `sicCode07` (with empty `terms` arrays — no-ops). This matches the
    exact structure produced by the website's industry-section filter so the
    aggregation counts line up with the website figures."""
    industries_branch = {
        "nested": {
            "path": "Industries",
            "query": {"bool": {"should": [
                {"terms": {f"Industries.SicIndustry_{i}.keyword": [section_name]}}
                for i in (1, 2, 3, 4)
            ]}},
        }
    }
    placeholder_paths = ("sicCode_2", "sicCode_4", "sicCode07", "sicCode_3")
    placeholder_branches = [
        {
            "nested": {
                "path": path,
                "query": {"bool": {"should": [
                    {"terms": {f"{path}.SicNumber_{i}": []}}
                    for i in (1, 2, 3, 4)
                ]}},
            }
        }
        for path in placeholder_paths
    ]
    return {
        "bool": {
            "should": [industries_branch] + placeholder_branches
        }
    }


# Section letters in the fixed order the filters-aggregation buckets come back.
SECTION_ORDER = list(INDUSTRY_SECTIONS.keys())  # A, B, C, ... U


def _section_filters_agg():
    """`filters` aggregation, ARRAY form: one anonymous bucket per section.

    The array form is used (not the keyed/object form) because the API's
    response formatter only renders anonymous filter buckets. Buckets come back
    in the same order as SECTION_ORDER, so map results positionally:
        for letter, bucket in zip(SECTION_ORDER, buckets): ...
    """
    return {
        "filters": {
            "filters": [
                _industry_section_filter(INDUSTRY_SECTIONS[letter])
                for letter in SECTION_ORDER
            ]
        }
    }


# ---------------------------------------------------------------------------
# Shared breakdown aggregations
# ---------------------------------------------------------------------------

BREAKDOWN_AGGS = {
    "by_region": {
        "nested": {"path": "RegAddress_Modified"},
        "aggs": {
            "regions": {
                "terms": {
                    "field": "RegAddress_Modified.region.keyword",
                    "size": 30,
                }
            }
        },
    },
    "by_risk": {
        "terms": {
            "field": "internationalScoreDescription.keyword",
            "size": 15,
        }
    },
    # Industry distribution by SIC section, counted as COMPANIES (filters agg
    # over Industries.SicIndustry_1..4). Buckets are keyed by section letter.
    "by_section": _section_filters_agg(),
    "by_turnover": {
        "nested": {"path": "statutoryAccounts"},
        "aggs": {
            "latest": {
                "filter": {"term": {"statutoryAccounts.latestYearBoolean": True}},
                "aggs": {
                    "bands": {
                        "range": {
                            "field": "statutoryAccounts.turnover",
                            "ranges": [
                                {"key": "1 to 500K",      "from": 1,           "to": 500000},
                                {"key": "500K to 1M",     "from": 500000,      "to": 1000000},
                                {"key": "1M to 5M",       "from": 1000000,     "to": 5000000},
                                {"key": "5M to 10M",      "from": 5000000,     "to": 10000000},
                                {"key": "10M to 100M",    "from": 10000000,    "to": 100000000},
                                {"key": "100M to 500M",   "from": 100000000,   "to": 500000000},
                                {"key": "500M to 1B",     "from": 500000000,   "to": 1000000000},
                                {"key": "Greater Than 1B","from": 1000000000},
                            ],
                        }
                    }
                },
            }
        },
    },
}


def _make_breakdown_query(must_clauses, must_not_clauses):
    return {
        "size": 0,
        "track_total_hits": True,
        "query": {"bool": {"must": must_clauses, "must_not": must_not_clauses}},
        "aggs": BREAKDOWN_AGGS,
    }


def build_query_templates(male_definition=None):
    """Build the QUERY_TEMPLATES dict for the chosen male definition."""
    defn_key = male_definition or DEFAULT_MALE_DEFINITION
    defn = MALE_OWNED_DEFINITIONS[defn_key]

    return {
        # --- Totals ---
        "active_total": {
            "label": "Active Companies (live + named + non-dormant)",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {"bool": {
                    "must": BASE_MUST,
                    "must_not": DORMANT_EXCLUSION,
                }},
            },
            "extract": "total",
        },
        "female_total": {
            "label": "Female-Owned Businesses (total)",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {"bool": {
                    "must": FEMALE_OWNED_MUST,
                    "must_not": DORMANT_EXCLUSION,
                }},
            },
            "extract": "total",
        },
        "male_total": {
            "label": f"Male-Owned Businesses — {defn['label']}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {"bool": {
                    "must": defn["must"],
                    "must_not": defn.get("must_not", []),
                }},
            },
            "extract": "total",
            "male_definition": defn_key,
        },

        # --- Female breakdown (region / risk / SIC / turnover) ---
        "female_breakdown": {
            "label": "Female-Owned — region / risk / industry-section / turnover breakdown",
            "dsl": _make_breakdown_query(
                must_clauses=FEMALE_OWNED_MUST,
                must_not_clauses=DORMANT_EXCLUSION,
            ),
            "extract": ["by_region", "by_risk", "by_section", "by_turnover"],
        },

        # --- Male breakdown (optional) ---
        "male_breakdown": {
            "label": f"Male-Owned — region / risk / industry-section / turnover breakdown [{defn_key}]",
            "dsl": _make_breakdown_query(
                must_clauses=defn["must"],
                must_not_clauses=defn.get("must_not", []),
            ),
            "extract": ["by_region", "by_risk", "by_section", "by_turnover"],
            "optional": True,
        },
    }


# ---------------------------------------------------------------------------
# SIC code -> section letter (UK SIC 2007)
# ---------------------------------------------------------------------------

def sic_to_section(sic_str):
    """Map a SicNumber_1 value to its UK SIC 2007 section letter (A-U)."""
    if not sic_str:
        return None
    s = sic_str.strip()
    if s in ("99999", "74990", "7499", "9999"):
        return None  # dormant codes — excluded
    try:
        n = int(s) // 1000  # first two digits
    except ValueError:
        return None
    if   1 <= n <= 3:   return "A"
    elif 5 <= n <= 9:   return "B"
    elif 10 <= n <= 33: return "C"
    elif n == 35:       return "D"
    elif 36 <= n <= 39: return "E"
    elif 41 <= n <= 43: return "F"
    elif 45 <= n <= 47: return "G"
    elif 49 <= n <= 53: return "H"
    elif 55 <= n <= 56: return "I"
    elif 58 <= n <= 63: return "J"
    elif 64 <= n <= 66: return "K"
    elif n == 68:       return "L"
    elif 69 <= n <= 75: return "M"
    elif 77 <= n <= 82: return "N"
    elif n == 84:       return "O"
    elif n == 85:       return "P"
    elif 86 <= n <= 88: return "Q"
    elif 90 <= n <= 93: return "R"
    elif 94 <= n <= 96: return "S"
    elif 97 <= n <= 98: return "T"
    elif n == 99:       return "U"
    return None


# ---------------------------------------------------------------------------
# Risk band label map
# ---------------------------------------------------------------------------
# ES `internationalScoreDescription` values -> workbook Title Case labels.
# "not scored" is rendered as "Very High Risk" (data team convention).
RISK_BAND_LABEL_MAP = {
    "very low risk": "Very Low Risk",
    "low risk":      "Low Risk",
    "moderate risk": "Moderate Risk",
    "high risk":     "High Risk",
    "not scored":    "Very High Risk",
}


# ---------------------------------------------------------------------------
# Region normaliser
# ---------------------------------------------------------------------------
REGION_LABEL_FIXES = {
    "yorkshire and the humber ": "yorkshire and the humber",
}

def normalise_region(label):
    if not label:
        return None
    s = str(label).strip().lower().replace("  ", " ")
    return REGION_LABEL_FIXES.get(s, s)


# ---------------------------------------------------------------------------
# Turnover row label -> bucket key
# ---------------------------------------------------------------------------
# The 500M-1B ES bucket is folded into 100M-500M (workbook has no 500M-1B row).
TURNOVER_ROW_TO_KEY = {
    "1 to 500K":       "1 to 500K",
    "500K to 1M":      "500K to 1M",
    "1M to 5M":        "1M to 5M",
    "5M to 10M":       "5M to 10M",
    "10M to 100M":     "10M to 100M",
    "100M to 500M":    "100M to 500M",
    "Greater Than 1B": "Greater Than 1B",
}


# ---------------------------------------------------------------------------
# Workbook layout (1-based row/col indices)
# ---------------------------------------------------------------------------
#
# TOTALS: active/female/male counts go into the TARGET MONTH COLUMN (auto-detected
# from row 2 — see populate.py). The column indices below are NOT used for totals.
#
# BREAKDOWN TABLES: always written to fixed columns regardless of the month.
#   Female: count_col=2 (B), pct_col=3 (C)
#   Male:   count_col=6 (F), pct_col=7 (G)

WORKBOOK_LAYOUT = {
    "sheet_name": "Gender Index",
    "month_header_row": 2,      # row where month labels live
    "month_header_start_col": 3,  # first month column (C)
    "totals": {
        "active":  {"row": 3},
        "female":  {"row": 4},
        "male":    {"row": 5},
    },
    # NOTE: The Industry table is the ONLY breakdown where the Female and Male
    # sides are sorted independently — Female labels in col A are ordered by
    # ascending Female count, Male labels in col E by ascending Male count.
    # The same SIC section letter therefore lives on different rows on the two
    # sides. `male_label_col` MUST be set to 5 here so populate.py reads the
    # Male row label from col E instead of col A; otherwise every Male count
    # lands next to the wrong section letter. See SKILL.md for details.
    "industry": {
        "rows": (12, 32),
        "label_col": 1,
        "male_label_col": 5,
        "female_count_col": 2, "female_pct_col": 3,
        "male_count_col":   6, "male_pct_col":   7,
    },
    "regions": {
        "rows": (39, 50),
        "label_col": 1,
        "female_count_col": 2, "female_pct_col": 3,
        "male_count_col":   6, "male_pct_col":   7,
    },
    "risk": {
        "rows": (57, 61),
        "label_col": 1,
        "female_count_col": 2, "female_pct_col": 3,
        "male_count_col":   6, "male_pct_col":   7,
    },
    "turnover": {
        "rows": (68, 74),
        "label_col": 1,
        "female_count_col": 2, "female_pct_col": 3,
        "male_count_col":   6, "male_pct_col":   7,
    },
}
