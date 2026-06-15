"""Query templates and mappings for the Ethnicity Index fillup skill.

Everything in this file is meant to be edited by the user. The orchestrator
(`populate.py`) imports these constants and uses them — it does not define any
queries of its own.

------------------------------------------------------------------------------
v2 — Aligned to the canonical DataGardener "data team" methodology
------------------------------------------------------------------------------
This file now reuses the same generic cohort scaffolding as
`data-team-monthly-fillup/queries.py`, so both reports count companies the
same way:

  * BASE_MUST / BASE_MUST_NOT  — the shared "live UK company" base:
      live status + non-empty businessName + dormant SIC excluded.
  * Ethnic cohort              — BASE + industryTagList = "ethnic"
      (replaces the old `is_ethnic_ownership` boolean so the headline
       matches the data team's Ethnic Minority Business Owners figure).
  * SIC industry breakdown     — 21 per-section count queries filtering the
      nested `Industries.SicIndustry_N.keyword` names (A–U), the 4-slot OR
      the data team uses, instead of bucketing raw `sicCode07` numbers.

Region, risk and turnover are single-valued fields, so they are still pulled
from one combined aggregation (identical result to per-bucket counts, fewer
credits).
"""

# ===========================================================================
# 1. CANONICAL COHORT BASE  (generic — shared with data-team-monthly-fillup)
# ===========================================================================
# The data team's standard query template has 3 always-on filters:
#   1. companyStatus = "live"                              (must)
#   2. businessName != ""                                  (must)
#   3. dormant SIC codes excluded across all 4 nested
#      sicCode07 slots                                     (must_not)
# Any cohort-specific filter (industryTagList, region, risk band, …) is
# layered on top. The "live" filter already excludes dissolved / removed /
# in-administration, so there is no separate "non-dissolved" base.

BASE_MUST = [
    {"term": {"companyStatus.keyword": "live"}},
    {"bool": {"must_not": [{"match": {"businessName.keyword": ""}}]}},
]

# Dormant SIC exclusion — 4 nested sicCode07 slots.
BASE_MUST_NOT = [
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"]}}}},
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"]}}}},
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"]}}}},
    {"nested": {"path": "sicCode07",
                "query": {"terms": {"sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"]}}}},
]


# ===========================================================================
# 2. COHORT FILTERS
# ===========================================================================
# Ethnic cohort = canonical base + industryTagList contains "ethnic".
# This matches the data team's "Ethnic Minority Business Owners" definition.
# (To revert to the old boolean-field behaviour, swap the extra `must` clause
#  for {"term": {"is_ethnic_ownership": True}} and drop the BASE filters.)
ETHNIC_MUST = BASE_MUST + [{"terms": {"industryTagList.keyword": ["ethnic"]}}]
ETHNIC_MUST_NOT = BASE_MUST_NOT

ETHNIC_COHORT_FILTER = {
    "must": ETHNIC_MUST,
    "must_not": ETHNIC_MUST_NOT,
}

# "Active Companies" denominator (row 3) — the canonical base on its own
# (live + non-empty name + dormant SIC excluded). ~5.5M UK active companies.
ACTIVE_COHORT_FILTER = {
    "must": BASE_MUST,
    "must_not": BASE_MUST_NOT,
}

# Non-British ethnic = canonical base + is_non_british_owned flag.
# The is_non_british_owned flag is already ethnic-minority scoped, so no
# industryTagList="ethnic" clause is needed (matches the data team's
# reference query, the symmetric counterpart of British below).
NON_BRITISH_FILTER = {
    "must": BASE_MUST + [{"match": {"is_non_british_owned": True}}],
    "must_not": BASE_MUST_NOT,
}

# British ethnic = canonical base + is_british_owned flag.
# Mirrors the data team's reference query exactly: live + non-empty name +
# dormant SIC excluded + is_british_owned = true. (The is_british_owned flag
# is itself the British ethnic-minority cohort, so no industryTagList tag.)
BRITISH_ETHNIC_FILTER = {
    "must": BASE_MUST + [{"match": {"is_british_owned": True}}],
    "must_not": BASE_MUST_NOT,
}


# ===========================================================================
# 3. SIC INDUSTRY BREAKDOWN  (generic — shared with data-team-monthly-fillup)
# ===========================================================================
# The data team counts a company in SIC section X if ANY of its 4 nested
# Industries.SicIndustry_N slots equals section X's lowercase industry name.
# A terms aggregation on a single slot would under-count multi-SIC companies,
# so each of the 21 sections gets its own count query (the 4-slot OR below).

SIC_SECTION_LETTERS = list("ABCDEFGHIJKLMNOPQRSTU")  # 21 letters

# Section letter -> lowercase industry name stored in
# Industries.SicIndustry_*.keyword. If a section returns 0 hits the canonical
# string differs slightly — update the entry and every cohort picks up the fix.
SIC_INDUSTRY_NAMES = [
    "agriculture forestry and fishing",                          # A
    "mining and quarrying",                                      # B
    "manufacturing",                                             # C
    "electricity, gas, steam and air conditioning supply",       # D
    "water supply, sewerage, waste management and remediation activities",  # E
    "construction",                                              # F
    "wholesale and retail trade; repair of motor vehicles and motorcycles",  # G
    "transportation and storage",                                # H
    "accommodation and food service activities",                 # I
    "information and communication",                             # J
    "financial and insurance activities",                        # K
    "real estate activities",                                    # L
    "professional, scientific and technical activities",         # M
    "administrative and support service activities",             # N
    "public administration and defence; compulsory social security",  # O
    "education",                                                 # P
    "human health and social work activities",                   # Q
    "arts, entertainment and recreation",                        # R
    "other service activities",                                  # S
    "activities of households as employers; undifferentiated goods- and services-producing activities of households for own use",  # T
    "activities of extraterritorial organisations and bodies",   # U
]


def industry_filter(industry_name):
    """SHOULD across the 4 nested Industries.SicIndustry_N keyword slots.

    A company is counted if ANY of its primary/secondary/tertiary/quaternary
    SIC industry slots equals the given lowercase industry name.
    """
    return {
        "nested": {
            "path": "Industries",
            "query": {
                "bool": {
                    "should": [
                        {"terms": {f"Industries.SicIndustry_{i}.keyword": [industry_name]}}
                        for i in range(1, 5)
                    ]
                }
            },
        }
    }


def _sic_section_queries():
    """Build the 21 ethnic-cohort SIC-section count queries (keys sic_A … sic_U)."""
    out = {}
    for letter, industry in zip(SIC_SECTION_LETTERS, SIC_INDUSTRY_NAMES):
        out[f"sic_{letter}"] = {
            "label": f"Ethnic — Section {letter} ({industry})",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": ETHNIC_MUST + [industry_filter(industry)],
                        "must_not": ETHNIC_MUST_NOT,
                    }
                },
            },
            "extract": "total",
            # Tells populate.py which workbook SIC-section letter this feeds.
            "sic_section": letter,
        }
    return out


# ===========================================================================
# 3b. TURNOVER BANDS  (generic — canonical DataGardener turnover logic)
# ===========================================================================
# Turnover bands are NOT a simple range over statutoryAccounts.turnover. The
# canonical query switches field per record via statutoryAccounts.turnover_check:
#   * turnover_check = true  -> band tested on statutoryAccounts.estimated_turnover
#   * turnover_check = false -> band tested on statutoryAccounts.turnover
# Both branches live under a nested statutoryAccounts `should` (OR). Bounds are
# expressed in £THOUSANDS (gt 1, lt 500 == £1K–£500K) and are exclusive
# (gt / lt), matching the data team's reference query.

# (workbook_key, lo_thousands, hi_thousands).  hi = None => open-ended top band.
TURNOVER_BANDS = [
    ("1 to 500K",       1,        500),
    ("500K to 1M",      500,      1000),
    ("1M to 5M",        1000,     5000),
    ("5M to 10M",       5000,     10000),
    ("10M to 100M",     10000,    100000),
    ("100M to 500M",    100000,   500000),
    ("500M to 1B",      500000,   1000000),   # populate.py folds this into 100M-500M
    ("Greater Than 1B", 1000000,  None),
]


def turnover_band_filter(lo_k, hi_k):
    """Nested statutoryAccounts OR over estimated_turnover / turnover.

    Bounds are in £thousands and exclusive (gt/lt). `hi_k=None` => open-ended.
    The `boost` is carried over from the reference query; it does not affect
    counts (filter context), only relevance scoring.
    """
    def _range():
        r = {"gt": lo_k, "boost": 2}
        if hi_k is not None:
            r["lt"] = hi_k
        return r

    return {
        "nested": {
            "path": "statutoryAccounts",
            "query": {
                "bool": {
                    "should": [
                        {"bool": {"must": [
                            {"match": {"statutoryAccounts.turnover_check": True}},
                            {"range": {"statutoryAccounts.estimated_turnover": _range()}},
                        ]}},
                        {"bool": {"must": [
                            {"match": {"statutoryAccounts.turnover_check": False}},
                            {"range": {"statutoryAccounts.turnover": _range()}},
                        ]}},
                    ]
                }
            },
        }
    }


def _turnover_slug(key):
    """Stable query-name slug for a turnover band key (e.g. '1 to 500K' -> '1_to_500K')."""
    return key.replace(" ", "_").replace(">", "gt")


def _turnover_band_queries():
    """Build the ethnic-cohort turnover-band count queries (turnover_<band>)."""
    out = {}
    for key, lo, hi in TURNOVER_BANDS:
        out[f"turnover_{_turnover_slug(key)}"] = {
            "label": f"Ethnic — Turnover {key}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": ETHNIC_MUST + [turnover_band_filter(lo, hi)],
                        "must_not": ETHNIC_MUST_NOT,
                    }
                },
            },
            "extract": "total",
            # Tells populate.py which workbook turnover row this feeds.
            "turnover_band": key,
        }
    return out


# ===========================================================================
# 4. QUERY TEMPLATES
# ===========================================================================
# Each entry's `dsl` is the full ES body. `extract` tells the orchestrator
# how to pull the value(s) out:
#   "total"           -> hits.total.value          (a single integer)
#   ["by_region", …]  -> named aggregation buckets (region / risk / turnover)
# SIC-section entries also carry a `sic_section` letter (A–U).

QUERY_TEMPLATES = {
    # --- 1. Active companies (denominator) ---
    "active_total": {
        "label": "Active Companies (live + non-empty name + non-dormant)",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": ACTIVE_COHORT_FILTER},
        },
        "extract": "total",
    },

    # --- 2. Ethnic minorities total ---
    "ethnic_total": {
        "label": "Ethnic Minorities Companies (total)",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": ETHNIC_COHORT_FILTER},
        },
        "extract": "total",
    },

    # --- 3. Non-British ethnic minorities ---
    "non_british": {
        "label": "Non-British Ethnic Minorities",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": NON_BRITISH_FILTER},
        },
        "extract": "total",
    },

    # --- 4. British ethnic minorities ---
    "british": {
        "label": "British Ethnic Minorities",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": BRITISH_ETHNIC_FILTER},
        },
        "extract": "total",
    },

    # --- 5. Region + risk aggregation (single-valued fields) ---
    # SIC and turnover are handled by per-bucket queries below, so they are
    # NOT in here.
    "ethnic_breakdown": {
        "label": "Ethnic cohort — region / risk breakdown",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": ETHNIC_COHORT_FILTER},
            "aggs": {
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
            },
        },
        "extract": ["by_region", "by_risk"],
    },
}

# Append the 21 ethnic SIC-section queries (sic_A … sic_U).
QUERY_TEMPLATES.update(_sic_section_queries())

# Append the ethnic turnover-band queries (turnover_<band>).
QUERY_TEMPLATES.update(_turnover_band_queries())


# ===========================================================================
# 5. SIC code -> section letter (UK SIC 2007)  — kept for backward-compat
# ===========================================================================
# Only used if a caller still feeds raw `by_sic` codes to populate.py. The v2
# flow feeds `by_section` directly from the per-section queries above.

def sic_to_section(sic_str):
    """Map a 5-digit SIC code string to its UK SIC 2007 section letter (A-U)."""
    if not sic_str:
        return None
    s = sic_str.strip()
    if s in ("99999", "74990", "7499", "9999"):
        return "Not Specified"
    try:
        n = int(s) // 1000  # first 2 digits
    except ValueError:
        return None
    if   1 <= n <= 3:        return "A"
    elif 5 <= n <= 9:        return "B"
    elif 10 <= n <= 33:      return "C"
    elif n == 35:            return "D"
    elif 36 <= n <= 39:      return "E"
    elif 41 <= n <= 43:      return "F"
    elif 45 <= n <= 47:      return "G"
    elif 49 <= n <= 53:      return "H"
    elif 55 <= n <= 56:      return "I"
    elif 58 <= n <= 63:      return "J"
    elif 64 <= n <= 66:      return "K"
    elif n == 68:            return "L"
    elif 69 <= n <= 75:      return "M"
    elif 77 <= n <= 82:      return "N"
    elif n == 84:            return "O"
    elif n == 85:            return "P"
    elif 86 <= n <= 88:      return "Q"
    elif 90 <= n <= 93:      return "R"
    elif 94 <= n <= 96:      return "S"
    elif 97 <= n <= 98:      return "T"
    elif n == 99:            return "U"
    return None


# ===========================================================================
# 6. Risk band label map
# ===========================================================================
# The ES `internationalScoreDescription` field stores bucket labels exactly as
# below; the workbook uses Title Case. The "not scored" ES bucket is rendered
# as "Very High Risk" in the workbook by data-team convention.
RISK_BAND_LABEL_MAP = {
    "very low risk":  "Very Low Risk",
    "low risk":       "Low Risk",
    "moderate risk":  "Moderate Risk",
    "high risk":      "High Risk",
    "not scored":     "Very High Risk",
    # If the ES later returns a true "very high risk" bucket, add the mapping here:
    # "very high risk": "Very High Risk",
}


# ===========================================================================
# 7. Region-label normaliser (workbook col A vs ES regions field)
# ===========================================================================
REGION_LABEL_FIXES = {
    "yorkshire and the humber ": "yorkshire and the humber",
}

def normalise_region(label):
    if not label:
        return None
    s = str(label).strip().lower().replace("  ", " ")
    return REGION_LABEL_FIXES.get(s, s)


# ===========================================================================
# 8. Workbook layout — row indices (1-based)
# ===========================================================================
WORKBOOK_LAYOUT = {
    "totals": {
        "active":      {"row": 3, "col": 2},
        "ethnic":      {"row": 4, "col": 2},
        "non_british": {"row": 5, "col": 2},
        "british":     {"row": 6, "col": 2},
    },
    "regions": {
        "rows": (11, 22),
        "label_col": 1, "count_col": 2, "pct_col": 3,
    },
    "sic_sections": {
        "rows": (27, 47),
        "label_col": 1, "count_col": 2, "pct_col": 3,
    },
    "risk": {
        "rows": (52, 56),
        "label_col": 1, "count_col": 2, "pct_col": 3,
    },
    "turnover": {
        "rows": (65, 71),
        "label_col": 1, "count_col": 2, "pct_col": 3,
    },
}

# Turnover row label -> bucket key. The 500M-1B ES bucket is folded into
# 100M-500M because the workbook skips 500M-1B as its own row.
TURNOVER_ROW_TO_KEY = {
    "1 to 500K":        "1 to 500K",
    "500K to 1M":       "500K to 1M",
    "1M to 5M":         "1M to 5M",
    "5M to 10M":        "5M to 10M",
    "10M to 100M":      "10M to 100M",
    "100M to 500M":     "100M to 500M",   # populate.py also folds 500M-1B into this
    "Greater Than 1B":  "Greater Than 1B",
}
