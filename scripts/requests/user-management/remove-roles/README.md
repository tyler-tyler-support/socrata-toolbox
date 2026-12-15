# Remove Users from Roles - Workflow Guide

This directory contains a script to remove users from their roles on a Socrata domain (opendata.maryland.gov).

## Script: `remove-users-from-roles.py`

A safe, production-ready script for removing multiple users from their roles via the Socrata API.

## Workflow

### Step 1: Edit the User List

Open `remove-users-from-roles.py` and edit the `USERS_TO_REMOVE` list (around line 20):

```python
USERS_TO_REMOVE = [
    {
        "userid": "abc1-2def",           # Required: User ID from Socrata
        "email": "user@example.com",     # Optional: For reference
        "note": "Reason for removal"     # Optional: Why removing this user
    },
    {
        "userid": "xyz9-8hij",
        "email": "another@example.com",
        "note": "Left organization"
    }
    # Add more users as needed
]
```

**How to find User IDs:**
- Log into your Socrata domain as an admin
- Go to the user management page
- User IDs are typically shown in the URL or user details

### Step 2: Run in Dry-Run Mode (IMPORTANT!)

Always test first with dry-run to see what will happen without making changes:

```bash
cd scripts/requests/user-management/remove-roles
python3 remove-users-from-roles.py --dry-run
```

This will:
- Look up each user's role ID
- Show what would be deleted
- Make NO actual changes

**Review the output carefully!**

### Step 3: Execute the Removal

Once you've confirmed the dry-run looks correct:

```bash
python3 remove-users-from-roles.py --execute
```

You'll be prompted to type `CONFIRM` to proceed. This prevents accidental execution.

### Step 4: Review the Results

The script will output:
- Progress for each user
- Success/failure status
- Summary statistics
- Any errors encountered

## Command Line Options

```bash
# Dry run (default, safe)
python3 remove-users-from-roles.py --dry-run

# Execute with confirmation prompt
python3 remove-users-from-roles.py --execute

# Execute without confirmation (use with caution!)
python3 remove-users-from-roles.py --execute --no-confirm

# Use a different domain
python3 remove-users-from-roles.py --execute --domain data.example.gov

# Show help
python3 remove-users-from-roles.py --help
```

## How It Works

### Step-by-Step Process

For each user in the list:

1. **Fetch Role ID**
   ```
   GET https://{domain}/api/catalog/v1/users?ids={userid}
   ```
   - Retrieves user information including their role ID
   - Uses HTTP Basic Auth with API credentials

2. **Remove User from Role**
   ```
   DELETE https://{domain}/api/roles/{roleid}/users/{userid}
   ```
   - Removes the user from their assigned role
   - Requires authentication

### API Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/catalog/v1/users?ids={userid}` | GET | Get user's role ID |
| `/api/roles/{roleid}/users/{userid}` | DELETE | Remove user from role |

### Authentication

Uses HTTP Basic Authentication:
- **Username:** API Key (`API_KEY`)
- **Password:** API Secret (`API_SECRET`)

Credentials are defined at the top of the script:
```python
API_KEY = "your_api_key"
API_SECRET = "your_api_secret"
```

## Safety Features

✅ **Dry-run mode by default** - Won't make changes unless `--execute` is specified

✅ **Confirmation prompt** - Requires typing "CONFIRM" before executing

✅ **Detailed logging** - Shows exactly what's happening for each user

✅ **Error handling** - Continues processing even if one user fails

✅ **Summary report** - Shows success/failure counts at the end

## Example Output

### Dry Run:
```
======================================================================
REMOVE USERS FROM ROLES
======================================================================
Domain: opendata.maryland.gov
Users to process: 2
Mode: DRY RUN (no changes will be made)
======================================================================

Users to be removed:
  - user1@example.com (ID: abc1-2def)
    Note: Left organization
  - user2@example.com (ID: xyz9-8hij)
    Note: Contractor ended

[1/2] Processing user: user1@example.com (abc1-2def)
  → Fetching role ID...
  → Found role ID: role-123
  → Removing user from role...
  ✅ DRY RUN: Would DELETE https://opendata.maryland.gov/api/roles/role-123/users/abc1-2def

[2/2] Processing user: user2@example.com (xyz9-8hij)
  → Fetching role ID...
  → Found role ID: role-456
  → Removing user from role...
  ✅ DRY RUN: Would DELETE https://opendata.maryland.gov/api/roles/role-456/users/xyz9-8hij

======================================================================
SUMMARY
======================================================================
Total processed: 2
Successful: 2
Failed: 0
Not found: 0

⚠️  This was a DRY RUN - no actual changes were made
Run with --execute to actually remove users
======================================================================
```

### Execute Mode:
```
======================================================================
⚠️  WARNING: DESTRUCTIVE ACTION
======================================================================
You are about to remove 2 user(s) from roles on opendata.maryland.gov
This action cannot be undone!
======================================================================

Type 'CONFIRM' to proceed, or anything else to cancel: CONFIRM

[1/2] Processing user: user1@example.com (abc1-2def)
  → Fetching role ID...
  → Found role ID: role-123
  → Removing user from role...
  ✅ Successfully removed user from role

[2/2] Processing user: user2@example.com (xyz9-8hij)
  → Fetching role ID...
  → Found role ID: role-456
  → Removing user from role...
  ✅ Successfully removed user from role

======================================================================
SUMMARY
======================================================================
Total processed: 2
Successful: 2
Failed: 0
Not found: 0

✅ Operation completed
======================================================================
```

## Troubleshooting

### "Could not find role ID for user"
- The user ID may be incorrect
- The user may not exist on this domain
- The API credentials may not have permission to view user info

### "Failed with status 403"
- API credentials don't have permission to remove users from roles
- You may need admin-level credentials

### "Failed with status 404"
- The role ID or user ID doesn't exist
- The user may have already been removed

### "Request error: Connection timeout"
- Network connectivity issue
- Try again in a moment

## Best Practices

1. **Always dry-run first** - Never skip this step!

2. **Test with one user** - Before removing many users, test with just one

3. **Document removals** - Use the `note` field to explain why each user is being removed

4. **Keep backups** - Export user lists before making bulk changes

5. **Verify credentials** - Make sure your API credentials have the necessary permissions

6. **Check results** - Review the summary to ensure all expected users were processed

## Security Notes

- API credentials are stored in the script file
- Keep this script in a secure location
- Don't commit API credentials to version control
- Consider using environment variables for credentials in production

## Files in This Directory

- `remove-users-from-roles.py` - Main script
- `README.md` - This documentation
- `.gitignore` - (Recommended) Exclude sensitive files

## Need Help?

If you encounter issues:
1. Check the Socrata API documentation
2. Verify your API credentials have admin permissions
3. Test with a single user first
4. Review the error messages in the output
