"""Manual normalization rules for people and schools.

The workbook is never modified. Results tables on the site always show the
name and school exactly as recorded; these rules only decide which canonical
profile page a recorded value links to, and the name shown on that page.

Besides the explicit rules below, the build automatically merges values that
differ only in capitalization, accents, punctuation or spacing
("Cégep Garneau" / "Cegep Garneau"). Every merge and split is listed in
reports/identity-review.md after each build.
"""

# ---------------------------------------------------------------------------
# Values that are placeholders, not people or schools. They are displayed as
# recorded but never linked and never get a page.
# ---------------------------------------------------------------------------

NON_PERSON_NAMES = {"Redacted for privacy"}
NON_SCHOOL_VALUES = {"—", "Redacted for privacy"}

# ---------------------------------------------------------------------------
# SCHOOL_ALIASES: school as recorded -> canonical school name.
# Only obvious variants (abbreviations, punctuation, short forms, spelling
# slips) are merged.
# ---------------------------------------------------------------------------

SCHOOL_ALIASES = {
    # Abbreviations
    "U. T. S.": "University of Toronto Schools",
    "UCC": "Upper Canada College",
    "TFS High School": "Toronto French School",
    "ICAE": "Indus Center for Academic Excellence (ICAE)",
    "LCVI(Loyalist Collegiate & Vocational Institute)": "Loyalist C.V.I.",
    "Aldershot S.S.": "Aldershot High School",
    "Bell S.S.": "Bell High School",
    "Gloucester S.S.": "Gloucester High School",
    "Colonel Gray Sr. H.S.": "Colonel Gray Senior High",
    "Fort Richmond C. I.": "Fort Richmond Collegiate",
    "Harry Ainlay H.S.": "Harry Ainlay Composite High School",
    "John F. Ross Collegiate": "John F. Ross C. V. I.",
    "Lester B. Pearson Coll. of the Pacific": "Lester B. Pearson College",
    "Mt. Douglas SS": "Mount Douglas Secondary School",
    "Pui Ching M.S.": "Pui Ching Middle School",
    "St. Francis Xavier Secondary": "St. Francis Xavier Sec. School",
    "Steveston S.S.": "Steveston Senior Secondary School",
    "Strathcona Comp. S.S.": "Strathcona Composite High School",
    # Short forms of the same school name
    "Burnaby North": "Burnaby North Secondary School",
    "Carson Graham Secondary": "Carson Graham Secondary School",
    "Cupertino High": "Cupertino High School",
    "Dover Bay Secondary": "Dover Bay Secondary School",
    "George S. Henry": "George S. Henry Academy",
    "Handsworth": "Handsworth S.S.",
    "InGenius STEAM": "InGenius STEAM Education",
    "Magee Secondary": "Magee Secondary School",
    "Prince of Wales": "Prince of Wales Secondary School",
    "Prince of Wales Mini School": "Prince of Wales Secondary School",
    "SATEC @ W.A. Porter Collegiate Institute": "W. A. Porter Collegiate Institute",
    "Semiahmoo": "Semiahmoo Secondary School",
    "Strathcona Composite": "Strathcona Composite High School",
    "Strathcona High School": "Strathcona Composite High School",
    "Vincent Massey Secondary": "Vincent Massey Secondary School",
    "VSB/UBC": "VSB/UBC Transition School",
    "West Vancouver Secondary": "West Vancouver Secondary School",
    "Yale": "Yale Secondary School",
    "Yale Secondary": "Yale Secondary School",
    # Quebec colleges (CEGEPs) recorded under different forms of one name
    "Andre-Grasset Cegep": "André-Grasset",
    "Brebeuf Cegep": "Collège Jean-de-Brébeuf",
    "Jean-de-Brébeuf": "Collège Jean-de-Brébeuf",
    "Champlain College": "Champlain Regional College",
    "College Edouard Montpetit": "Édouard-Montpetit",
    "Edouard Montpetit College": "Édouard-Montpetit",
    "Dawson Cegep": "Dawson College",
    "François-Xavier-Ganneau": "Cégep Garneau",
    "Maisoneuve": "Collège de Maisonneuve",
    "Merici Cegep": "College Merici",
    "Sainte-Foy": "Cégep de Sainte-Foy",
    "Vanier": "Vanier College",
    "Vanier Cegep": "Vanier College",
    # Spelling / capitalization slips
    "North Huston Academy of Science and Mathematics": "North Houston Academy",
    "Sir John a. Macdonald Collegiate Institute": "Sir John A. Macdonald Collegiate Institute",
}

# Reviewed and deliberately kept separate (different institutions, or not
# clearly the same): Centennial Collegiate / Centennial Collegiate and
# Vocational Institute / Centennial S.S.; Queen Elizabeth High School /
# Queen Elizabeth S.S.; the Sir Winston Churchill schools; Westmount C.I. /
# Westmount Secondary School / Westmount Charter School; Abbotsford
# Collegiate / Abbotsford Senior Secondary School; Steveston-London S.S.;
# Detroit Country Day Middle School; Tsinghua University H.S. / Tsinghua
# International School; Cégep de l'Outaouais / College De L’Outaouais;
# CEGEP de L'Assomption / Collège de l'Assomption; Snowdon Campus of Vanier
# College; Richmond S.S. / Richmond Secondary; Hon. Vincent Massey S.S. /
# Vincent Massey High School; Sir John A. Macdonald Secondary School.

# ---------------------------------------------------------------------------
# PERSON_ALIASES: name as recorded -> canonical name.
# ---------------------------------------------------------------------------

PERSON_ALIASES = {
    # Same student recorded surname-first in another result list
    # (same school and adjacent years in every case).
    "Braverman Boris": "Boris Braverman",   # CPhO/CAP 2006
    "Zhao Yufei": "Yufei Zhao",             # CPhO/CAP 2006
    "Fei Lin": "Lin Fei",                   # CPhO/CAP 2006
    "Sukhdeo Devanand": "Devanand Sukhdeo", # CPhO/CAP 2006
    "Nandra Mandheerej": "Mandheerej Nandra",  # CPhO/CAP 1999
    "Yang Qi Yue": "Qi Yue Yang",           # CBO 2025 vs CEO 2025, Crofton House School
    # Display order only: these lists record the surname first
    # (CPhO/CAP 2006 and 1998). The table still shows the recorded text.
    "Kaifosh Patrick": "Patrick Kaifosh",
    "Karpachevskyy Taras": "Taras Karpachevskyy",
    "Dzurzov Aleksandar": "Aleksandar Dzurzov",
    "Zhang Barry": "Barry Zhang",
    "Kramer Eric": "Eric Kramer",
    "Sue-Chue-Lam Derek": "Derek Sue-Chue-Lam",
    "Slack Jake": "Jake Slack",
    "Gravel Simon": "Simon Gravel",
    # Capitalization slip
    "RIchard Ma": "Richard Ma",
}

# Probable spelling variants NOT merged because the workbook alone does not
# prove they are the same student. To merge one, move it into
# PERSON_ALIASES above.
#   "Jonathan Zang": "Jonathan Zung",       # UTS, CPhO/CAP 2009 vs 2010
#   "Sonny Chen": "Sonny Chan",             # Western Canada HS, CPhO/CAP 1998 vs 1999
#   "Jonathan Duel": "Jonathan Ruel",       # Cégep Garneau, CPhO/CAP 2001 vs 2002
#   "Jeff Mottebheid": "Jeff Mottershead",  # Strathcona, CPhO/CAP 1996 vs 1997
#   "Amy Li": "Amy Lie",                    # Marc Garneau CI, CBO 2022 vs 2024-2026

# ---------------------------------------------------------------------------
# PERSON_SPLITS: results recorded under one name that belong to a different
# student. Key: (name as recorded, contest code, year). Value: URL slug of
# the separate profile. Results with the same slug form one profile. All
# other results with that name stay on the main profile.
#
# The workbook's own leaderboards group results by name, so a split is only
# made where the records cannot be the same student and the split does not
# change any leaderboard total.
# ---------------------------------------------------------------------------

PERSON_SPLITS = {
    # CMO 1998 (Albert Campbell C.I.) is 23 years before CAAO 2021-2023 (UTS).
    ("Adrian Tang", "CMO", 1998): "adrian-tang-1998",
    # CMO 2001 (UTS) is 22 years before CEO 2023 (Point Grey Secondary).
    ("Liang Hong", "CMO", 2001): "liang-hong-2001",
    # CCO 2015 (Vincent Massey S.S.) is 8 years before CBO 2023 (St. George's).
    ("Andrew Li", "CCO", 2015): "andrew-li-2015",
    # CMO 2018 (Sir Winston Churchill S.S.) is 7 years before CBO 2025 (Pinetree).
    ("Victor Wang", "CMO", 2018): "victor-wang-2018",
    # CBO 2019 (St. George's School) is 6 years before CEO 2025 (St. Andrew's College).
    ("Ethan Liu", "CBO", 2019): "ethan-liu-2019",
    # Same year, schools in Toronto (CCO) and Vancouver (CBO).
    ("Ryan Zhang", "CBO", 2026): "ryan-zhang-west-point-grey-academy",
}
