"""Read-only sample data for the homepage's "Featured Community
Opportunities" preview.

This is explicitly placeholder content, not the real opportunity system
(that's Phase 4's OpportunityRepository). It exists so the homepage can
show something concrete instead of an empty section, and is clearly
fictional sample data rather than live records.
"""

import os

from core.atomic_io import read_json
from core.paths import app_data_dir

DATA_DIR = app_data_dir()
SAMPLE_OPPORTUNITIES_FILE = os.path.join(DATA_DIR, "sample_opportunities.json")

_DEFAULT_SAMPLE_OPPORTUNITIES = [
    {
        "title": "Weekend Food Distribution",
        "organization": "Community Food Network",
        "category": "Hunger Relief",
        "location": "Riverside Community Center",
    },
    {
        "title": "Neighborhood Cleanup",
        "organization": "Green Coast Initiative",
        "category": "Environment",
        "location": "Lakeside Park",
    },
    {
        "title": "Elementary School Tutoring",
        "organization": "Bright Futures Tutoring",
        "category": "Education",
        "location": "Maple Street Elementary",
    },
    {
        "title": "Animal Shelter Assistance",
        "organization": "Paws & Care Rescue",
        "category": "Animal Welfare",
        "location": "Paws & Care Shelter",
    },
]


def get_featured_opportunities() -> list[dict]:
    return read_json(SAMPLE_OPPORTUNITIES_FILE, _DEFAULT_SAMPLE_OPPORTUNITIES)
