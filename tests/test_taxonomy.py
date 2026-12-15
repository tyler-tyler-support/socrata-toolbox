import pytest

from portal.taxonomy import CATEGORY_ORDER, categorize

NACHO_CATEGORIES = ["Datasets", "Publishing", "Users & Roles", "Admin", "Other"]


def test_category_order_matches_nacho():
    assert CATEGORY_ORDER == NACHO_CATEGORIES


@pytest.mark.parametrize(
    "script_id,expected",
    [
        ("requests/configurations/get-configurations-cookie-auth.py", ("Admin", "Configurations")),
        ("requests/data-management/dataset-lister/dataset-lister.py", ("Datasets", "Listing & export")),
        ("requests/data-management/paged-csv-export/paged-export.py", ("Datasets", "Listing & export")),
        ("requests/data-management/publish-datasets/get_schema.py", ("Publishing", "Publish")),
        ("requests/data-management/revision-and-metadata/customer/update_dataset_metadata.py", ("Publishing", "Customer patterns")),
        ("requests/data-management/revision-and-metadata/examples/update_dataset_metadata.py", ("Publishing", "Examples")),
        ("requests/data-management/revision-and-metadata/create_simple_dataset.py", ("Publishing", "Revisions & metadata")),
        ("requests/user-management/remove-roles/remove-users-from-roles.py", ("Users & Roles", "Role removal")),
        ("requests/story-management/story-search/list-story-uids.py", ("Other", "Story search")),
        ("utilities/4x4-swap/4x4-swap.py", ("Other", "4x4 swap")),
        ("socrata-api-runner.py", ("Other", "API runner")),
        ("something/unknown.py", ("Other", "")),
    ],
)
def test_categorize(script_id, expected):
    assert categorize(script_id) == expected
