"""Synthetic insurance claims. Everything here is made up: no real people, policies or carriers."""

import random
from datetime import datetime, timedelta, timezone

LOCATIONS = [
    ("Chicago", "IL", "60605"), ("Naperville", "IL", "60540"), ("Peoria", "IL", "61602"),
    ("Milwaukee", "WI", "53202"), ("Madison", "WI", "53703"), ("Indianapolis", "IN", "46204"),
    ("Detroit", "MI", "48226"), ("Columbus", "OH", "43215"), ("Minneapolis", "MN", "55401"),
    ("Dallas", "TX", "75201"), ("Houston", "TX", "77002"), ("Denver", "CO", "80202"),
    ("Tampa", "FL", "33602"), ("Miami", "FL", "33130"), ("Sacramento", "CA", "95814"),
]

FIRST = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Avery", "Quinn", "Drew",
         "Sam", "Parker", "Reese", "Rowan", "Skyler", "Emerson", "Hayden", "Logan", "Kendall", "Blake"]
LAST = ["Sample", "Testerson", "Example", "Placeholder", "Demo", "Mockley", "Fakeworth", "Synth",
        "Dummy", "Notreal"]

ADJUSTERS = [
    {"id": "ADJ-101", "name": "Adjuster One", "region": "Midwest"},
    {"id": "ADJ-102", "name": "Adjuster Two", "region": "Midwest"},
    {"id": "ADJ-201", "name": "Adjuster Three", "region": "South"},
    {"id": "ADJ-202", "name": "Adjuster Four", "region": "South"},
    {"id": "ADJ-301", "name": "Adjuster Five", "region": "West"},
]

VEHICLES = [("Toyota", "Camry"), ("Honda", "CR-V"), ("Ford", "F-150"), ("Tesla", "Model 3"),
            ("Chevrolet", "Equinox"), ("Subaru", "Outback"), ("Hyundai", "Tucson"), ("BMW", "X3")]

# Each claim type: line of business, reserve range, summary templates, note templates.
# Notes are varied on purpose so semantic search has something to find
# ("ceiling stain after a storm" should match a roof leak claim even without the word "roof").
CLAIM_TYPES = {
    "collision": {
        "lob": "auto", "reserve": (1500, 45000),
        "summaries": [
            "Rear-ended at a stoplight; bumper and trunk damage.",
            "Intersection collision; other driver ran a red light.",
            "Single-vehicle crash into a guardrail on an icy highway.",
            "Side-swiped while merging; door and mirror damage.",
        ],
        "notes": [
            "Insured reports the other driver admitted fault at the scene. Police report requested.",
            "Photos show crumpled rear bumper and misaligned trunk lid. Estimate from body shop pending.",
            "Airbags deployed. Insured taken to urgent care, released same day. Possible injury exposure.",
            "Vehicle towed to a preferred shop. Frame damage suspected; may be a total loss.",
            "Dashcam footage received confirming the other vehicle entered on red. Strong subrogation potential.",
            "Rental car authorized for up to 14 days while repairs are completed.",
            "Black ice reported on the overpass; no other vehicles involved.",
        ],
    },
    "hail_auto": {
        "lob": "auto", "reserve": (800, 12000),
        "summaries": ["Hail storm left dents across hood and roof of the vehicle.",
                      "Vehicle parked outside during a severe hail storm; windshield cracked."],
        "notes": [
            "Dozens of golf-ball-sized dents on the hood and roof. Paintless dent repair recommended.",
            "Windshield cracked from impact; glass vendor scheduled for replacement.",
            "Storm confirmed by weather service for the zip code on the date of loss.",
            "Insured parked in an open lot; no covered parking available.",
        ],
    },
    "auto_theft": {
        "lob": "auto", "reserve": (5000, 60000),
        "summaries": ["Vehicle stolen from apartment parking garage overnight.",
                      "Catalytic converter cut off while the car was parked on the street."],
        "notes": [
            "Police report filed; vehicle entered into the stolen vehicle database.",
            "Insured had both keys. No signs of forced entry noted by the garage camera.",
            "Catalytic converter missing; loud exhaust noted on startup. Shop confirmed saw marks.",
            "Recovered vehicle found stripped two weeks later. Evaluating for total loss.",
            "Inconsistent timeline in recorded statement; referred to special investigations.",
        ],
    },
    "water_damage": {
        "lob": "property", "reserve": (2000, 80000),
        "summaries": ["Water stain spreading on the upstairs ceiling after heavy rain.",
                      "Basement flooded after the sump pump failed during a storm.",
                      "Burst supply line under the kitchen sink soaked cabinets and flooring.",
                      "Upstairs washing machine hose leaked into the ceiling below."],
        "notes": [
            "Brown stain on the bedroom ceiling growing after each storm. Drywall is soft to the touch.",
            "Sump pump stopped during the power outage; two feet of water in the finished basement.",
            "Mitigation company on site with dehumidifiers and fans. Moisture readings still high.",
            "Mold observed behind baseboards. Need to check policy mold sublimit.",
            "Supply line failure was sudden and accidental; covered peril. Plumber invoice received.",
            "Insured asks whether sewer backup endorsement applies; reviewing policy forms.",
        ],
    },
    "wind_hail_roof": {
        "lob": "property", "reserve": (4000, 50000),
        "summaries": ["Shingles torn off the roof during a windstorm.",
                      "Hail damaged roof, gutters and siding."],
        "notes": [
            "Inspector found missing shingles on the north slope and lifted flashing near the chimney.",
            "Granule loss and bruising consistent with hail. Roof is about 15 years old.",
            "Interior leak in the attic after the storm; tarp installed as temporary repair.",
            "Contractor estimate includes full roof replacement; reviewing for matching requirements.",
            "Neighboring homes on the same street also filed roof claims after the storm.",
        ],
    },
    "fire": {
        "lob": "property", "reserve": (10000, 250000),
        "summaries": ["Kitchen fire from unattended stovetop; smoke damage throughout.",
                      "Electrical fire in the garage spread to the attic."],
        "notes": [
            "Fire department report confirms grease fire on the stove. Kitchen cabinets destroyed.",
            "Heavy smoke and soot on second floor walls; contents cleaning vendor assigned.",
            "Family displaced; additional living expense approved for a hotel stay.",
            "Cause and origin expert retained for the garage fire; suspect faulty extension cord.",
            "Contents inventory submitted with over 300 line items.",
        ],
    },
    "frozen_pipe": {
        "lob": "property", "reserve": (3000, 40000),
        "summaries": ["Pipe froze and burst in an exterior wall during a cold snap."],
        "notes": [
            "Pipe in the exterior wall burst during subzero temperatures while the insured traveled.",
            "Thermostat was set to 55 degrees; heat was maintained, so freeze exclusion may not apply.",
            "Water ran for several hours before a neighbor noticed water coming from the door.",
            "Hardwood floors cupped; flooring contractor recommends replacement of the main level.",
        ],
    },
    "burglary": {
        "lob": "property", "reserve": (1000, 30000),
        "summaries": ["Home broken into while the family was on vacation; electronics stolen."],
        "notes": [
            "Back door forced open. Police report filed the same day.",
            "Stolen items include two laptops, a television and jewelry. Receipts requested.",
            "Jewelry exceeds the policy sublimit unless scheduled; checking for a personal articles floater.",
            "Security system was not armed at the time of the break-in.",
        ],
    },
}

STATUSES = ["open", "open", "open", "in_review", "closed", "closed", "subrogation"]


def _money(rng, low, high) -> float:
    return round(rng.uniform(low, high), 2)


def generate_claims(n: int = 200, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    claims = []
    for i in range(1, n + 1):
        claim_type = rng.choice(list(CLAIM_TYPES))
        spec = CLAIM_TYPES[claim_type]
        city, state, zip_code = rng.choice(LOCATIONS)
        loss_date = now - timedelta(days=rng.randint(1, 540))
        reported = loss_date + timedelta(days=rng.randint(0, 10))
        status = rng.choice(STATUSES)
        reserve = _money(rng, *spec["reserve"])
        paid = round(reserve * rng.uniform(0.4, 1.0), 2) if status in ("closed", "subrogation") else 0.0

        notes = []
        note_time = reported
        for text in rng.sample(spec["notes"], k=min(len(spec["notes"]), rng.randint(2, 4))):
            note_time += timedelta(hours=rng.randint(4, 72))
            notes.append({"at": note_time, "author": "adjuster", "text": text})

        claim = {
            "_id": f"CLM-2026-{i:05d}",
            "schema_version": 1,
            "line_of_business": spec["lob"],
            "claim_type": claim_type,
            "status": status,
            "loss_date": loss_date,
            "reported_date": reported,
            "location": {"city": city, "state": state, "zip": zip_code},
            "insured": {"name": f"{rng.choice(FIRST)} {rng.choice(LAST)}"},
            "policy": {
                "policy_number": f"POL-{rng.randint(100000, 999999)}",
                "product": "personal_auto" if spec["lob"] == "auto" else "homeowners",
                "deductible": rng.choice([250, 500, 1000, 2500]),
            },
            "adjuster": rng.choice(ADJUSTERS),
            "reserve_amount": reserve,
            "paid_amount": paid,
            "fraud_review": claim_type == "auto_theft" and rng.random() < 0.3,
            "summary": rng.choice(spec["summaries"]),
            "notes": notes,
        }
        # Polymorphic pattern: auto claims carry a vehicle, property claims carry a dwelling.
        if spec["lob"] == "auto":
            make, model = rng.choice(VEHICLES)
            claim["vehicle"] = {"year": rng.randint(2012, 2026), "make": make, "model": model}
        else:
            claim["dwelling"] = {
                "year_built": rng.randint(1925, 2022),
                "construction": rng.choice(["frame", "masonry", "brick veneer"]),
                "roof_age_years": rng.randint(1, 25),
            }
        claims.append(claim)
    return claims
