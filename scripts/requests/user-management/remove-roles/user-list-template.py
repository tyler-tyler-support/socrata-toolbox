# User List Template
#
# Copy this format into the USERS_TO_REMOVE list in remove-users-from-roles.py
#
# Format:
# {
#     "userid": "xxxx-xxxx",           # REQUIRED: The Socrata user ID
#     "email": "user@example.com",     # OPTIONAL: For your reference
#     "note": "Reason for removal"     # OPTIONAL: Document why removing
# }

USERS_TO_REMOVE = [
    # Example 1: Full information
    {
        "userid": "abc1-2def",
        "email": "john.doe@example.com",
        "note": "Left organization on 2025-01-15"
    },

    # Example 2: Minimal (just user ID)
    {
        "userid": "xyz9-8hij",
        "email": "",
        "note": ""
    },

    # Example 3: With detailed note
    {
        "userid": "mno5-6pqr",
        "email": "contractor@example.com",
        "note": "Contract ended 2025-01-31, no longer needs access"
    },

    # Add your users below:
    # {
    #     "userid": "",
    #     "email": "",
    #     "note": ""
    # },
]

# How to find User IDs:
# 1. Log into https://opendata.maryland.gov as admin
# 2. Go to Settings → Users
# 3. Click on a user - their ID is in the URL
#    Example: https://opendata.maryland.gov/admin/users/abc1-2def
#                                                         ^^^^^^^^^^^
#                                                         User ID
#
# OR
#
# 4. Use the API:
#    curl -u "API_KEY:API_SECRET" \
#      "https://opendata.maryland.gov/api/catalog/v1/users?q=email@example.com"
