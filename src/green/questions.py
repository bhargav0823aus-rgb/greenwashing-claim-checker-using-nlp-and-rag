"""Questions with known answers, written by hand after reading the reports.

A passage counts as correct if it matches the pattern, so an answer stated on several pages can be
found on any of them.
"""
QUESTIONS = [
    ("AGL", "How much did operated emissions fall compared with the FY19 baseline?", r"23\.3\s*%"),
    ("AGL", "What cut in scope 1 and 2 emissions is AGL aiming for by FY35?", r"at least 52\s*%"),
    ("AGL", "How big is the pipeline of renewable and firming projects?", r"6\.2 GW"),
    ("AGL", "How much new renewable and firming capacity does AGL want by the end of 2035?", r"12 GW"),
    ("AGL", "What is the interim capacity target for 2030?", r"5 GW"),
    ("AGL", "Which power station closing was the main reason emissions dropped?", r"closure of (the )?Liddell"),
    ("AGL", "When was the Torrens Island Battery completed?", r"30 September 2023"),
    ("AGL", "What stake does AGL have in Gippsland Skies Offshore Wind?", r"20\s*% interest"),
    ("AGL", "How large is the proposed wind farm at Pottinger Energy Park?", r"1\.2 GW wind"),
    ("AGL", "How much energy per year will the new long-term purchase agreements deliver to business customers?", r"251 GWh"),
    ("AGL", "What size is the solar farm at Cadell Almond Orchard?", r"4\.9 MW"),
    ("AGL", "How much renewable and firming capacity is contracted or in delivery since FY23?", r"978 MW"),
    ("Origin", "What were total scope 1 and 2 emissions under operational control?", r"17,756"),
    ("Origin", "What share of scope 1 equity emissions came from Eraring?", r"86 per cent"),
    ("Origin", "What is the 2030 target for emissions intensity?", r"40 per cent"),
    ("Origin", "By how many tonnes does Origin plan to cut absolute equity emissions by 2030?", r"20 million tonnes"),
    ("Origin", "How much did flaring, venting and leaks emit?", r"266 kt"),
    ("Origin", "What is Origin's share of Australia Pacific LNG?", r"27\.5 per cent"),
    ("Origin", "Which wind farm is the priority for development?", r"Yanco Delta"),
    ("Origin", "How big is the Ruby Hills wind project?", r"870 MW"),
    ("Origin", "How much was spent on wind and solar development opportunities?", r"\$181 million"),
    ("Origin", "What interest did Origin buy in Climatech Zero?", r"20 per cent interest"),
    ("Origin", "What share of Octopus electricity is renewable?", r"100 per cent renewable"),
    ("Origin", "What were scope 1 and 2 emissions for Integrated Gas?", r"2,748 kt"),
]
