"""Query definitions for the Data Team monthly fillup skill.

Everything in this file is meant to be edited by the user. The orchestrator
(`populate.py`) imports these constants and uses them — it doesn't define any
queries of its own.

Three things you'll typically want to tweak:

1. LIVE_ANCHORS — the rows that should be filled from a live ES query rather
   than from a trend projection. Each entry is a DSL body + an `extract`
   function that pulls the integer out of the response.

2. BASE_MUST / BASE_MUST_NOT — the canonical cohort base used by every
   anchor query. Reuse these in your queries to stay consistent with how
   the data team defines "live UK company" (live + non-empty name +
   dormant SIC excluded).

3. OUTLIER_THRESHOLD, PROJ_COLS_COUNT — projection tuning. Defaults are tuned
   for the slow drift seen in this workbook (most rows move <1% MoM).
"""

# ---------------------------------------------------------------------------
# Canonical cohort filter — used by EVERY anchor query
# ---------------------------------------------------------------------------
# The data team's standard query template has 3 always-on filters:
#   1. companyStatus = "live"  (must)
#   2. businessName != ""      (must, expressed as bool/must_not on empty match)
#   3. dormant SIC codes excluded across all 4 nested sicCode07 slots (must_not)
# Any cohort-specific filter (industryTagList, region, risk band, etc.) is
# layered on top. There is no separate "non-dissolved" base — the live filter
# already excludes dissolved/removed/in-administration/etc.

# Director-age DOB cutoffs (dd/MM/yyyy), computed from the run date so the
# age bands stay correct each month. Matches the data team's reference query
# (e.g. "Under 30" = born on/after today-30y).
from datetime import date as _date
_today = _date.today()
def _dob_cutoff(years):
    try:
        d = _today.replace(year=_today.year - years)
    except ValueError:        # 29 Feb in a non-leap target year
        d = _today.replace(year=_today.year - years, day=28)
    return d.strftime("%d/%m/%Y")
_DOB_30 = _dob_cutoff(30)
_DOB_55 = _dob_cutoff(55)

# 5-year incorporation window for the "Financial Insights / Five Years"
# region & industry breakdowns (rows 204-237): companies registered in the
# last 5 years (companyRegistrationDate > today-5y and <= yesterday).
from datetime import timedelta as _timedelta
_FIVE_YR_GT = _dob_cutoff(5)                              # today - 5 years
_FIVE_YR_LTE = (_today - _timedelta(days=1)).strftime("%d/%m/%Y")
_FIVE_YEAR_REG_RANGE = {"range": {"companyRegistrationDate": {
    "gt": _FIVE_YR_GT, "lte": _FIVE_YR_LTE, "format": "dd/MM/yyyy"
}}}

# Live status — goes in must
BASE_MUST = [
    {"term": {"companyStatus.keyword": "live"}},
    {"bool": {"must_not": [{"match": {"businessName.keyword": ""}}]}},
]

# Dormant SIC exclusion — goes in must_not (4 nested sicCode07 slots)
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



# ---------------------------------------------------------------------------
# Projection knobs
# ---------------------------------------------------------------------------

# How many historical month columns to use when computing the projection
# delta. The script always starts at column E (March 2026 in the v1 sheet)
# and walks left. 4 means: use Mar, Feb, Jan, Dec to compute the next-month
# delta — enough to be robust against one bad month.
PROJ_COLS_COUNT = 4

# If any single-month relative delta in the historical window exceeds this
# threshold, drop it from the median calculation. 0.20 means "any month
# that changes by more than 20% is almost certainly a data error in the
# historical column, not a real signal". For volatile metrics (e.g. the
# export-declaration row that's been falling ~8% MoM) you may want to raise
# this so real trends aren't truncated.
OUTLIER_THRESHOLD = 0.20


# ---------------------------------------------------------------------------
# Live anchor queries
# ---------------------------------------------------------------------------
#
# Each entry maps a row index in the workbook -> a query spec.
# The orchestrator will print these for the conversation to run via the MCP,
# capture their results, and overlay them on top of the trend-projected
# values.
#
# Schema for each entry:
#   row (int): row index (1-based, matches openpyxl)
#   label (str): short human label, used in the trace output
#   dsl (dict): full ES query body to send to execute_query
#   extract (str): how to pull the integer from the response. Supported:
#     - "total_hits"                                  -> the `hits.total.value`
#     - "aggs.<name>.doc_count"                       -> nested agg doc_count
#     - "aggs.<name>.buckets[<key>].doc_count"        -> a specific bucket count
#
# When adding a new anchor, prefer narrow, count-only queries (`size: 0,
# track_total_hits: true`) so they cost the minimum number of credits.

# ---------------------------------------------------------------------------
# Region row maps — workbook row index per region, per section
# ---------------------------------------------------------------------------
# The same 12 region labels recur in many sections, just at different row
# offsets. The helper below builds one anchor per (row, region) pair so we
# don't have to copy-paste 12 dicts per section.

REGION_NAMES = [
    "london",
    "south east",
    "north west",
    "east of england",
    "west midlands",
    "yorkshire and the humber",
    "east midlands",
    "south west",
    "north east",
    "scotland",
    "wales",
    "northern ireland",
]

# Section → (first_row, list of region names in workbook order).
# Always 12 rows, always in the same order, so first_row + index maps cleanly.
REGION_SECTIONS = {
    "ethnic":         8,   # rows  8-19  — Ethnic Minority Business Owners
    "female_owned":   83,  # rows 83-94  — Female-Owned Businesses
    "active_importer": 136,  # rows 136-147 — Active Importers regional
    "active_exporter": 149,  # rows 149-160 — Active Exporters regional
    "total_live":     204,  # rows 204-215 — Location-Based Targeting (all live)
}


def _region_filter(region):
    """Nested ES filter for a single region label."""
    return {
        "nested": {
            "path": "RegAddress_Modified",
            "query": {
                "terms": {"RegAddress_Modified.region.keyword": [region]}
            },
        }
    }


def _region_anchors(section_key, must_clauses, must_not_clauses, label_prefix):
    """Generate 12 region-row anchors for a workbook section.

    Each anchor reuses the section's cohort filters and adds a nested region
    filter. The section's `first_row` in REGION_SECTIONS determines which
    workbook rows the anchors map to.
    """
    first_row = REGION_SECTIONS[section_key]
    return [
        {
            "row": first_row + i,
            "label": f"{label_prefix} — {region.title()} (region)",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": must_clauses + [_region_filter(region)],
                        "must_not": must_not_clauses,
                    }
                },
            },
            "extract": "total_hits",
        }
        for i, region in enumerate(REGION_NAMES)
    ]


# Cohort-specific extensions. Every cohort = BASE_MUST + its tag/range filter,
# and every cohort uses the same BASE_MUST_NOT (dormant SIC exclusion).

_ETHNIC_MUST = BASE_MUST + [{"terms": {"industryTagList.keyword": ["ethnic"]}}]
_ETHNIC_MUST_NOT = BASE_MUST_NOT

_FEMALE_MUST = BASE_MUST + [{"term": {"industryTagList.keyword": "female owned"}}]
_FEMALE_MUST_NOT = BASE_MUST_NOT

_B_CORP_MUST = BASE_MUST + [{"term": {"industryTagList.keyword": "b corp"}}]
_B_CORP_MUST_NOT = BASE_MUST_NOT

# Active Importer / Exporter cohorts use the twelve-month import/export
# counters. If your team defines "active" using `five_year_*_count` or
# `statutoryAccounts.export` instead, swap the range clause below — every
# region anchor in that section picks up the change automatically.
_ACTIVE_IMPORTER_MUST = BASE_MUST + [
    {"match": {"hasImportData": True}}
]
_ACTIVE_IMPORTER_MUST_NOT = BASE_MUST_NOT

_ACTIVE_EXPORTER_MUST = BASE_MUST + [
    {"match": {"hasExportData": True}}
]
_ACTIVE_EXPORTER_MUST_NOT = BASE_MUST_NOT

# NOTE: the workbook's "Region-Wise" (204-215) and "Industry Wise" (217-237)
# blocks count companies REGISTERED IN THE LAST 5 YEARS (verified: London
# 5yr ~800k vs ~1.5M all-time), so the 5-year window is part of this base.
_TOTAL_LIVE_MUST = BASE_MUST + [_FIVE_YEAR_REG_RANGE]
_TOTAL_LIVE_MUST_NOT = BASE_MUST_NOT


# ---------------------------------------------------------------------------
# SIC industry breakdown maps — workbook row index per SIC section letter
# ---------------------------------------------------------------------------
# Same 21 UK SIC 2007 sections (A-U) appear in multiple cohorts. Each row
# block is 21 consecutive rows in the same order. The helper below builds
# one anchor per (row, section) pair, filtering via the nested
# `Industries.SicIndustry_N.keyword` field that holds the lowercase
# industry name (matches the user's reference query format).

# Section letter -> lowercase industry name as stored in
# Industries.SicIndustry_*.keyword. If a section returns 0 hits, the
# canonical string may differ slightly (e.g. "wholesale and retail trade"
# vs "wholesale and retail trade; repair of motor vehicles and motorcycles");
# update this list and every cohort that uses it picks up the change.
SIC_SECTION_LETTERS = list("ABCDEFGHIJKLMNOPQRSTU")  # 21 letters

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

# Section → first_row of the 21 SIC-section breakdown block.
SIC_SECTIONS_ROWS = {
    "ethnic":       21,   # rows 21-41   — Ethnic Minority by SIC section
    "b_corp":       55,   # rows 55-75   — B Corp by SIC section
    "female_owned": 96,   # rows 96-116  — Female Owned by SIC section
    "total_live":   217,  # rows 217-237 — Total Live by SIC section (labels = industry names)
}


def _industry_filter(industry_name):
    """SHOULD across the 4 nested Industries.SicIndustry_N keyword fields.

    Matches the user's reference query: a company is counted if ANY of its
    primary/secondary/tertiary/quaternary SIC industry slots equals the
    given lowercase industry name.
    """
    return {
        "nested": {
            "path": "Industries",
            "query": {
                "bool": {
                    "should": [
                        # 4-slot OR across the nested Industries SIC name fields,
                        # per the data team's reference query (a company is
                        # counted if ANY of its primary/secondary/tertiary/
                        # quaternary SIC industry slots equals this section name).
                        {"terms": {f"Industries.SicIndustry_{i}.keyword": [industry_name]}}
                        for i in range(1, 5)
                    ]
                }
            },
        }
    }


def _sic_section_anchors(section_key, must_clauses, must_not_clauses, label_prefix):
    """Generate 21 SIC section anchors (A-U) for a workbook section.

    Each anchor reuses the section's cohort filters and adds a nested
    Industries filter for one of the 21 UK SIC 2007 sections.
    """
    first_row = SIC_SECTIONS_ROWS[section_key]
    return [
        {
            "row": first_row + i,
            "label": f"{label_prefix} — Section {letter} ({industry})",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": must_clauses + [_industry_filter(industry)],
                        "must_not": must_not_clauses,
                    }
                },
            },
            "extract": "total_hits",
        }
        for i, (letter, industry) in enumerate(
            zip(SIC_SECTION_LETTERS, SIC_INDUSTRY_NAMES)
        )
    ]


# (B Corp and Total Live cohort constants are defined near the top, alongside
# the other cohort bases — see _B_CORP_MUST / _TOTAL_LIVE_MUST.)


def _msme_must(category):
    """MSME band cohort — STRICT_LIVE + msmeCategory + non-empty name."""
    return _cohort_must({"term": {"msmeCategory.keyword": category}})


# ---------------------------------------------------------------------------
# Risk band maps — workbook row index per risk band, per section
# ---------------------------------------------------------------------------
# Each section's risk-analysis block has 5 rows, always in the same order:
# Very Low / Low / Moderate / High / Very High. The ES field
# `internationalScoreDescription.keyword` holds the lowercase band, EXCEPT
# the workbook's "Very High Risk" row maps to the ES "not scored" bucket
# (data team convention — same mapping the ethnicity-index-fillup skill uses).

# (workbook_label, es_keyword) in the exact row order they appear.
RISK_BANDS = [
    ("Very Low Risk", "very low risk"),
    ("Low Risk",      "low risk"),
    ("Moderate Risk", "moderate risk"),
    ("High Risk",     "high risk"),
    ("Very High Risk", "not scored"),
]

RISK_SECTIONS_ROWS = {
    "ethnic": 43,   # rows 43-47 — Ethnic Minority Risk Analysis
}


def _risk_band_filter(es_keyword):
    """Filter for one risk band by its ES keyword value."""
    return {
        "terms": {"internationalScoreDescription.keyword": [es_keyword]}
    }


def _risk_band_anchors(section_key, must_clauses, must_not_clauses, label_prefix):
    """Generate 5 risk-band anchors for a workbook section.

    Each anchor reuses the section's cohort filters and adds the
    internationalScoreDescription filter for one of the 5 bands.
    """
    first_row = RISK_SECTIONS_ROWS[section_key]
    return [
        {
            "row": first_row + i,
            "label": f"{label_prefix} — {workbook_label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": must_clauses + [_risk_band_filter(es_keyword)],
                        "must_not": must_not_clauses,
                    }
                },
            },
            "extract": "total_hits",
        }
        for i, (workbook_label, es_keyword) in enumerate(RISK_BANDS)
    ]


LIVE_ANCHORS = [
    {
        "row": 195,
        "label": "Total live companies",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST,
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },
    # MSME band breakdown — one query, four buckets.
    {
        "row": 191,
        "label": "Micro companies",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"term": {"msmeCategory.keyword": "Micro"}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },
    {
        "row": 192,
        "label": "Small companies",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"term": {"msmeCategory.keyword": "Small"}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },
    {
        "row": 193,
        "label": "Medium companies",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"term": {"msmeCategory.keyword": "Medium"}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },
    {
        "row": 194,
        "label": "Large Enterprises",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"term": {"msmeCategory.keyword": "Large Enterprise"}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # ----- Section 1: Ethnic Minority Business Owners (row 2) -----
    # Cohort = live + dormant-SIC excluded + non-empty businessName +
    # industryTagList contains "ethnic". Matches the data team's
    # canonical methodology.
    {
        "row": 2,
        "label": "Ethnic Minority Business Owners (total)",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"terms": {"industryTagList.keyword": ["ethnic"]}},
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # ----- Section 1: Ethnic Minority — Region-Wise breakdown (rows 8-19) -----
    # Same cohort as row 2, plus a nested region filter on
    # RegAddress_Modified.region. The data team's published Region-Wise
    # London count is ~104K (Mar 2026 = 104,224); the trend projection
    # was returning ~103,425 — pin all 12 region rows to live counts.
    *_region_anchors("ethnic", _ETHNIC_MUST, _ETHNIC_MUST_NOT,
                     "Ethnic Minority"),

    # ----- Section 1: Ethnic Minority — Industry Wise (rows 21-41) -----
    # Same cohort as row 2 + nested Industries.SicIndustry_N filter for
    # each UK SIC 2007 section letter A-U. The trend projection was
    # drifting all 21 rows down ~0.5% per month — pin each to a live
    # count instead. Matches the user's reference query format.
    *_sic_section_anchors("ethnic", _ETHNIC_MUST, _ETHNIC_MUST_NOT,
                          "Ethnic Minority"),

    # ----- Section 1: Ethnic Minority — Risk Analysis (rows 43-47) -----
    # Same cohort as row 2 + filter on internationalScoreDescription
    # for each of the 5 risk bands. The workbook's "Very High Risk" row
    # maps to the ES "not scored" bucket per data team convention.
    # Matches the user's reference query format.
    *_risk_band_anchors("ethnic", _ETHNIC_MUST, _ETHNIC_MUST_NOT,
                        "Ethnic Minority"),

    # ----- Section 3: Female Owned Businesses (row 77) -----
    {
        "row": 77,
        "label": "Female Owned Businesses (total)",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"term": {"industryTagList.keyword": "female owned"}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # ----- Section 3: Female Owned — Region-Wise breakdown (rows 83-94) -----
    # Same cohort as row 77 + nested region filter.
    *_region_anchors("female_owned", _FEMALE_MUST, _FEMALE_MUST_NOT,
                     "Female Owned"),

    # ----- Section 3: Female Owned — Industry Wise (rows 96-116) -----
    # Same cohort as row 77 + nested Industries.SicIndustry_N filter
    # per SIC section letter A-U. Uses the verified Industries query shape.
    *_sic_section_anchors("female_owned", _FEMALE_MUST, _FEMALE_MUST_NOT,
                          "Female Owned"),

    # ----- Section 7: Active Importers — Regionwise (rows 136-147) -----
    # Cohort = live + dormant-SIC excluded + twelve_month_import_count > 0.
    # If the data team uses a different "active" definition (e.g.
    # five_year_import_count), update _ACTIVE_IMPORTER_MUST at the top of
    # this file — all 12 region anchors pick up the change automatically.
    *_region_anchors("active_importer",
                     _ACTIVE_IMPORTER_MUST, _ACTIVE_IMPORTER_MUST_NOT,
                     "Active Importer"),

    # ----- Section 7: Active Exporters — Regionwise (rows 149-160) -----
    *_region_anchors("active_exporter",
                     _ACTIVE_EXPORTER_MUST, _ACTIVE_EXPORTER_MUST_NOT,
                     "Active Exporter"),

    # ----- Section 12: Total Live Companies — Location-Based Targeting (rows 204-215) -----
    # Same cohort as row 195 (STRICT_LIVE + non-empty businessName), broken
    # down by region.
    *_region_anchors("total_live", _TOTAL_LIVE_MUST, _TOTAL_LIVE_MUST_NOT,
                     "Total Live"),

    # ----- Section 13: Total Live Companies — SIC Code breakdown (rows 217-237) -----
    # Same cohort as row 195 (STRICT_LIVE) + nested Industries.SicIndustry_N
    # filter. Row labels are full industry names rather than letters, but
    # cells follow the same 21-row A-U order.
    *_sic_section_anchors("total_live", _TOTAL_LIVE_MUST, _TOTAL_LIVE_MUST_NOT,
                          "Total Live"),

    # ----- Section 2: B Corp Certified (row 49) -----
    {
        "row": 49,
        "label": "B Corp Certified Businesses",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"term": {"industryTagList.keyword": "b corp"}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # ----- Section 2: B Corp — Industry Wise (rows 55-75) -----
    # Same cohort as row 49 (industryTagList="b corp" + not dissolved) +
    # nested Industries.SicIndustry_N filter per SIC section letter A-U.
    # B Corp counts per section are small (most <20) so trend projection
    # is noisy — live anchors are more reliable.
    *_sic_section_anchors("b_corp", _B_CORP_MUST, _B_CORP_MUST_NOT,
                          "B Corp"),

    # ----- Section 5: IFRS Companies (row 122) -----
    {
        "row": 122,
        "label": "IFRS Companies",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"nested": {
                            "path": "statutoryAccounts",
                            "query": {"term": {"statutoryAccounts.accountType.keyword": "ifrs"}}
                        }}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # ----- Section 6: Foreign-currency account filers (rows 126-127) -----
    # Currency breakdown via industryTagList (verified: fx_euro ~8.5k EUR,
    # fx_usd ~9.0k USD). Row 124 (Total) and row 128 (Others) use currency
    # tags not yet confirmed, so they are left to projection.
    *[
        {
            "row": row,
            "label": f"Foreign-currency filers — {ccy_label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": BASE_MUST + [
                            {"terms": {"industryTagList.keyword": [tag]}}
                        ],
                        "must_not": BASE_MUST_NOT,
                    }
                },
            },
            "extract": "total_hits",
        }
        for row, ccy_label, tag in [
            (126, "EUR", "fx_euro"),
            (127, "USD", "fx_usd"),
        ]
    ],

    # ----- Section 7: Export value on balance sheet (rows 197-199) -----
    # ifrs_exchangeRateEffect: present = declares an export value (Total),
    # > 1 = Profit, < 1 = Loss (verified vs workbook: Profit ~992, and
    # Profit + Loss == Total).
    *[
        {
            "row": row,
            "label": f"Export value on balance sheet — {sub_label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": BASE_MUST + [fx_clause],
                        "must_not": BASE_MUST_NOT,
                    }
                },
            },
            "extract": "total_hits",
        }
        for row, sub_label, fx_clause in [
            (197, "Count (Total)", {"exists": {"field": "ifrs_exchangeRateEffect"}}),
            (198, "Profit",        {"range": {"ifrs_exchangeRateEffect": {"gt": 1}}}),
            (199, "Loss",          {"range": {"ifrs_exchangeRateEffect": {"lt": 1}}}),
        ]
    ],

    # ----- Companies with the most properties (rows 281-283) -----
    # hasLandCorporate=true + numLanCorporate threshold (verified vs workbook:
    # >5 ~76.6k, >50 ~3.3k, >100 ~1.7k).
    *[
        {
            "row": row,
            "label": f"Companies with the most properties — {band_label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": BASE_MUST + [
                            {"match": {"hasLandCorporate": True}},
                            {"range": {"numLanCorporate": {"gte": threshold}}},
                        ],
                        "must_not": BASE_MUST_NOT,
                    }
                },
            },
            "extract": "total_hits",
        }
        for row, band_label, threshold in [
            (281, "More than 5",   5),
            (282, "More than 50",  50),
            (283, "More than 100", 100),
        ]
    ],

    # ----- Property / land ownership (rows 285-286) -----
    # Companies owning land by tenure, via nested landCoporateDetails.tenure
    # (verified vs workbook: Freehold ~452k, Leasehold ~289k).
    *[
        {
            "row": row,
            "label": f"Property/land ownership — {tenure_label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": BASE_MUST + [
                            {"nested": {"path": "landCoporateDetails", "query": {
                                "terms": {"landCoporateDetails.tenure.keyword": [tenure]}
                            }}}
                        ],
                        "must_not": BASE_MUST_NOT,
                    }
                },
            },
            "extract": "total_hits",
        }
        for row, tenure_label, tenure in [
            (285, "Leasehold", "leasehold"),
            (286, "Freehold",  "freehold"),
        ]
    ],

    # ----- Section 8: Companies with foreign UBOs (row 162) -----
    {
        "row": 162,
        "label": "Non-British owned companies",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"nested": {"path": "ultimateCompanyCountryList", "query": {
                            "exists": {"field": "ultimateCompanyCountryList.ultimateCompanyCountry.keyword"}
                        }}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # ----- Section 8: Foreign UBO Top 5 Countries (rows 164-168) -----
    # Count of COMPANIES whose ultimate company country is the given foreign
    # country, via the nested ultimateCompanyCountryList.ultimateCompanyCountry
    # keyword (verified vs workbook: USA ~21k, Lux ~6.9k, etc.). Note the
    # dotted "u.s.a." value. This list only holds non-UK ultimate countries.
    *[
        {
            "row": row,
            "label": f"Foreign UBOs — {label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": BASE_MUST + [
                            {"nested": {
                                "path": "ultimateCompanyCountryList",
                                "query": {
                                    "terms": {
                                        "ultimateCompanyCountryList.ultimateCompanyCountry.keyword": countries
                                    }
                                },
                            }},
                        ],
                        "must_not": BASE_MUST_NOT,
                    }
                },
            },
            "extract": "total_hits",
        }
        for row, label, countries in [
            (164, "Country 1 (USA)",         ["u.s.a."]),
            (165, "Country 2 (Luxembourg)",  ["luxembourg"]),
            (166, "Country 3 (Germany)",     ["germany"]),
            (167, "Country 4 (France)",      ["france"]),
            (168, "Country 5 (Netherlands)", ["netherlands"]),
        ]
    ],

    # ----- Section 9: Charges (rows 170, 172-174) -----
    # R170 = companies with at least one charge registered in the last
    # 3 years. R172-R174 = breakdown of CHARGES (nested docs) by status:
    # outstanding / satisfied / part-satisfied. These count charge
    # documents, not companies, so they use nested aggregations.

    # R170: companies with charges in last 3 years
    {
        "row": 170,
        "label": "Charge Holder Insights — companies with charges (last 3 years)",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"nested": {
                            "path": "mortgagesObj",
                            "query": {
                                "range": {
                                    "mortgagesObj.createdDate": {"gte": "now-3y/d"}
                                }
                            },
                        }}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # R172-R174: charge-status breakdown — count of COMPANIES with at least
    # one charge in the given status. Status is derived from the
    # mortgagesObj.memorandumNature code (verified vs workbook: Outstanding
    # ~614k). The MCP execute_query tool returns only hits.total, so these
    # MUST be count queries (not aggregations).
    *[
        {
            "row": row,
            "label": f"Charges — {status_label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": BASE_MUST + [
                            {"nested": {"path": "mortgagesObj", "query": {
                                "terms": {"mortgagesObj.memorandumNature.keyword": codes}
                            }}}
                        ],
                        "must_not": BASE_MUST_NOT,
                    }
                },
            },
            "extract": "total_hits",
        }
        for row, status_label, codes in [
            (172, "Outstanding",    ["t", "u", "v", "w", "x", "y", "z", ""]),
            (173, "Satisfied",      ["b", "f", "p", "r"]),
            (174, "Part-Satisfied", ["s"]),
        ]
    ],

    # ----- Section 4: Directors Age Data (rows 118-120) -----
    # Count of COMPANIES with at least one CURRENT director whose DOB falls
    # in the age band. DOB is at the double-nested
    # directorsData.detailedInformation.birthdDate, matched with explicit
    # dd/MM/yyyy cutoffs per the data team's reference query. Count queries
    # only (the MCP execute_query tool returns hits.total).
    *[
        {
            "row": row,
            "label": f"Directors — {age_label}",
            "dsl": {
                "size": 0,
                "track_total_hits": True,
                "query": {
                    "bool": {
                        "must": BASE_MUST + [
                            {"nested": {"path": "directorsData", "query": {"bool": {"must": [
                                {"terms": {"directorsData.appointment.keyword": ["current appointment"]}},
                                {"nested": {"path": "directorsData.detailedInformation", "query": {
                                    "range": {"directorsData.detailedInformation.birthdDate": dob_range}
                                }}},
                            ]}}}}
                        ],
                        "must_not": BASE_MUST_NOT,
                    }
                },
            },
            "extract": "total_hits",
        }
        for row, age_label, dob_range in [
            (118, "Under 30 years", {"gte": _DOB_30, "format": "dd/MM/yyyy"}),
            (119, "30-55 years",    {"gte": _DOB_55, "lt": _DOB_30, "format": "dd/MM/yyyy"}),
            (120, "More than 55",   {"lt": _DOB_55, "format": "dd/MM/yyyy"}),
        ]
    ],

    # ----- Section 15: Gender Analysis (rows 292-293) -----
    # TODO: VERIFY — the workbook's R292/R293 totals were 2,082,778
    # (Male) and 752,472 (Female) in Mar 2026. R293 (Female) exactly
    # matches R77 (Female Owned Businesses), so it uses the same
    # `industryTagList="female owned"` filter. R292 (Male) doesn't
    # match any of the three "male-owned" definitions used by the
    # gender-index skill; best guess below is companies where ALL
    # current directors are male and no female (~2.8M cohort).
    {
        "row": 292,
        "label": "Gender Analysis — Male",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"nested": {
                            "path": "directorsData",
                            "query": {"bool": {"must": [
                                {"term": {"directorsData.appointment.keyword": "current appointment"}},
                                {"term": {"directorsData.directorGender.keyword": "male"}},
                            ]}}
                        }}
                    ],
                    "must_not": BASE_MUST_NOT + [
                        {"nested": {
                            "path": "directorsData",
                            "query": {"bool": {"must": [
                                {"term": {"directorsData.appointment.keyword": "current appointment"}},
                                {"terms": {"directorsData.directorGender.keyword": ["female", "unknown"]}},
                            ]}}
                        }}
                    ],
                }
            },
        },
        "extract": "total_hits",
    },
    {
        "row": 293,
        "label": "Gender Analysis — Female (= Female Owned total)",
        "dsl": {
            "size": 0,
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": BASE_MUST + [
                        {"term": {"industryTagList.keyword": "female owned"}}
                    ],
                    "must_not": BASE_MUST_NOT,
                }
            },
        },
        "extract": "total_hits",
    },

    # Add more anchor queries here as needed. The closer your anchor matches
    # the data team's methodology, the less the trend projection has to do.
]

# ---------------------------------------------------------------------------
# Rows whose LIVE query cannot reproduce the workbook's historical basis.
# These are removed from LIVE_ANCHORS so populate.py PROJECTS them from the
# recent monthly trend instead (which matches the established series).
#   292                Gender Analysis — Male (no definition reproduces the
#                       workbook's ~2.08M; the all-male-board count is ~2.85M).
# Revisit if the correct source fields are identified.
_PROJECT_ONLY_ROWS = (
    {292}                                           # gender — male
)
LIVE_ANCHORS = [a for a in LIVE_ANCHORS if a["row"] not in _PROJECT_ONLY_ROWS]



# ---------------------------------------------------------------------------
# Discovery query — run this ONCE to verify the 21 SIC industry name strings
# ---------------------------------------------------------------------------
# The SIC_INDUSTRY_NAMES list at the top of this file is my best guess at
# the exact lowercase strings stored in Industries.SicIndustry_N.keyword.
# Section A ("agriculture forestry and fishing") was confirmed by a user
# reference query, but B-U are unverified. If R21-R41 (Ethnic SIC) return
# non-zero but wrong counts, the names for some letters are off.
#
# Run this query once via execute_query and paste the bucket keys back —
# I'll update SIC_INDUSTRY_NAMES with the canonical strings and all 4 SIC
# cohorts (Ethnic, B Corp, Female Owned, Total Live) pick up the fix.
SIC_INDUSTRY_DISCOVERY_QUERY = {
    "size": 0,
    "aggs": {
        "industries": {
            "nested": {"path": "Industries"},
            "aggs": {
                "names": {
                    "terms": {
                        "field": "Industries.SicIndustry_1.keyword",
                        "size": 30,
                    }
                }
            },
        }
    },
}


# ---------------------------------------------------------------------------
# Row labels (for trace output)
# ---------------------------------------------------------------------------
# These are pulled from the workbook itself when running, but keeping a
# canonical map here lets you sanity-check that the workbook hasn't shifted
# (e.g. someone inserted a new row and pushed everything down by 1).

CANONICAL_ROW_LABELS = {
    2: "Ethnic Minority Business Owners — Total",
    49: "B Corp Certified Businesses — Total",
    77: "Female Owned Businesses — Total",
    118: "Directors <30 years",
    119: "Directors 30-55 years",
    120: "Directors >55 years",
    122: "IFRS Companies",
    124: "Foreign currency filers — Total",
    132: "Active importers + exporters — Total",
    162: "Companies with foreign UBOs",
    170: "Charges registered last 3 years",
    191: "MSMEs — Micro",
    192: "MSMEs — Small",
    193: "MSMEs — Medium",
    194: "MSMEs — Enterprise",
    195: "Total live companies",
    240: "Total UK properties",
    292: "Gender Analysis — Male",
    293: "Gender Analysis — Female",
}
