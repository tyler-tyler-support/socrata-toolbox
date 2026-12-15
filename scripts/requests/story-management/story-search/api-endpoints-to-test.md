# Socrata Story API Endpoints to Test

Test these URLs in your browser where you're already authenticated to data.ny.gov.
Look for endpoints that return a list of all stories (both public and private).

## Stories API Endpoints

### 1. List all stories (v1 API)
```
https://data.ny.gov/stories/api/v1/stories
```

### 2. List stories with query parameters
```
https://data.ny.gov/stories/api/v1/stories?limit=100
https://data.ny.gov/stories/api/v1/stories?includePrivate=true
https://data.ny.gov/stories/api/v1/stories?visibility=all
```

### 3. Views API (might include stories)
```
https://data.ny.gov/api/views?method=index
https://data.ny.gov/api/views?method=index&type=story
https://data.ny.gov/api/views.json?type=story
```

### 4. Catalog API with authentication
```
https://data.ny.gov/api/catalog/v1?only=story&limit=100
https://data.ny.gov/api/catalog/v1?only=story&limit=100&provenance=official
https://data.ny.gov/api/catalog/v1/domain/data.ny.gov?only=story
```

### 5. Admin/Management API
```
https://data.ny.gov/api/management/stories
https://data.ny.gov/api/admin/stories
https://data.ny.gov/api/publishing/v1/stories
```

### 6. Search API
```
https://data.ny.gov/api/search/v1?only=story&limit=100
https://data.ny.gov/api/catalog/v1/search?only=story&q=*
```

### 7. User/Ownership based
```
https://data.ny.gov/api/users/me/stories
https://data.ny.gov/api/views?method=mine&type=story
```

## What to Look For

When you find a working endpoint, look for:
- **Total count**: Should show ~85 stories total
- **Response format**: JSON array or object with list of stories
- **Story UIDs**: Each story should have an ID/UID field
- **Privacy status**: Should include both public and private stories

## Instructions

1. Open your browser where you're logged into data.ny.gov
2. Test each URL above
3. Look for responses that return story lists (not 404, 403, or authentication errors)
4. Check if the count matches ~85 stories
5. Share the working URL and a sample of the JSON response with me

## Current Known Working Endpoint

Individual story draft (we know this pattern works):
```
https://data.ny.gov/stories/api/v1/stories/{UID}/drafts/latest
```

We need to find the equivalent that lists ALL story UIDs.
