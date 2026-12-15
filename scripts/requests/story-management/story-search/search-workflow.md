# Story Search Workflow

## Current Approach from story-url-search.py

The existing script does this for a SINGLE story:
1. Gets story UID: `qzeh-89k8`
2. Fetches draft: `https://data.ny.gov/stories/api/v1/stories/qzeh-89k8/drafts/latest`
3. Searches the JSON response for the string `data.ny.gov/submit-app`

## What We Need to Do for ALL Stories

1. **Get list of all story UIDs** (this is what we need the API for)
   - Should return ~85 stories
   - Example response format we're looking for:
   ```json
   [
     {"id": "qzeh-89k8", "name": "Story Title 1"},
     {"id": "abc1-2def", "name": "Story Title 2"},
     ...
   ]
   ```

2. **For each UID, fetch the story draft content**
   - Use: `https://data.ny.gov/stories/api/v1/stories/{UID}/drafts/latest`
   - With authentication: `(API_KEY, API_SECRET)`

3. **Search each story's JSON for the target string**
   - Convert JSON to string
   - Search for: `data.ny.gov/submit-app`

## Authentication

The story-url-search.py uses:
```python
API_KEY = "your_api_key"
API_SECRET = "your_api_secret"

requests.get(url, auth=(API_KEY, API_SECRET))
```

We'll use the same credentials once we find the correct listing endpoint.

## Testing in Browser

When you test URLs in your authenticated browser:
- You won't need to pass credentials (cookies handle auth)
- Look for JSON responses with arrays/lists of stories
- Copy a working URL and sample response to share with me
