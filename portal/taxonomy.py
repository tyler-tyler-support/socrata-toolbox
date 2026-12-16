"""Map a script id (path under scripts/) to a (category, subcategory) for the portal tree."""

_DM = "requests/data-management/"
_UM = "requests/user-management/"
_RM = _DM + "revision-and-metadata/"

# (id prefix, category, subcategory); the longest matching prefix wins.
RULES = [
    ("requests/configurations/", "Admin", "Configurations"),
    (_DM + "dataset-lister/", "Datasets", "Listing & export"),
    (_DM + "dataset-exporter/", "Datasets", "Listing & export"),
    (_DM + "paged-csv-export/", "Datasets", "Listing & export"),
    (_DM + "publish-datasets/", "Publishing", "Revisions & working copies"),
    (_RM, "Publishing", "Metadata"),
    (_RM + "customer/", "Publishing", "Metadata"),
    (_RM + "examples/", "Publishing", "Metadata"),
    (_UM + "get-community-users/", "Users & Roles", "Lookup"),
    (_UM + "remove-roles/", "Users & Roles", "Roles & access"),
    (_UM + "rdw/", "Users & Roles", "Roles & access"),
    ("requests/story-management/", "Other", "Stories"),
    ("utilities/4x4-swap/", "Other", "Utilities"),
    ("utilities/shared/", "Other", "Utilities"),
    ("requests/troubleshooting/", "Other", "Utilities"),
    ("socrata-api-runner.py", "Other", "Utilities"),
]

CATEGORY_ORDER = ["Datasets", "Publishing", "Users & Roles", "Admin", "Other"]  # mirrors nacho ApiTroubleshooting


def categorize(script_id: str) -> tuple[str, str]:
    best = max((r for r in RULES if script_id.startswith(r[0])), key=lambda r: len(r[0]), default=None)
    return (best[1], best[2]) if best else ("Other", "")
