"""Map a script id (path under scripts/) to a (category, subcategory) for the portal tree."""

_DM = "requests/data-management/"
_UM = "requests/user-management/"
_RM = _DM + "revision-and-metadata/"

# (id prefix, category, subcategory); the longest matching prefix wins.
RULES = [
    ("requests/configurations/", "Domain & Configuration", "Configurations"),
    (_DM + "dataset-lister/", "Datasets", "Listing & export"),
    (_DM + "dataset-exporter/", "Datasets", "Listing & export"),
    (_DM + "paged-csv-export/", "Datasets", "Listing & export"),
    (_DM + "publish-datasets/", "Datasets", "Publishing"),
    (_RM, "Revisions & Metadata", "Revisions"),
    (_RM + "customer/", "Revisions & Metadata", "Customer patterns"),
    (_RM + "examples/", "Revisions & Metadata", "Examples"),
    (_UM + "get-community-users/", "Users & Roles", "User lookup"),
    (_UM + "remove-roles/", "Users & Roles", "Role removal"),
    (_UM + "rdw/", "Users & Roles", "Access updates"),
    ("requests/story-management/", "Stories", "Story search"),
    ("utilities/4x4-swap/", "Utilities", "4x4 swap"),
    ("utilities/shared/", "Utilities", "Shared auth helpers"),
    ("socrata-api-runner.py", "Utilities", "API runner"),
]

CATEGORY_ORDER = [
    "Domain & Configuration",
    "Datasets",
    "Revisions & Metadata",
    "Users & Roles",
    "Stories",
    "Utilities",
]


def categorize(script_id: str) -> tuple[str, str]:
    best = max((r for r in RULES if script_id.startswith(r[0])), key=lambda r: len(r[0]), default=None)
    return (best[1], best[2]) if best else ("Other", "")
