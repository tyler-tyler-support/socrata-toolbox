#!/usr/bin/env python3

import os
import re
import requests

# Define API credentials and identifiers
DOMAIN = "data.ny.gov"
UID = "2csh-ssf7"
API_KEY = os.environ.get("API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")

# Build the URL for the latest story draft
url = f"https://{DOMAIN}/stories/api/v1/stories/{UID}/drafts/latest"

# Make the request
story_req = requests.get(url, auth=(API_KEY, API_SECRET))

# Check for success
if story_req.status_code == 200:
    story_json = story_req.json()

    # Convert the JSON to a single string for searching
    content_str = str(story_json)

    # Regex pattern to match links like: https://data.ny.gov/submit-app
    pattern = r"https://data\.ny\.gov/submit-app"

    # Find all matches
    matches = re.findall(pattern, content_str, flags=re.IGNORECASE)

    # Get unique URLs
    unique_urls = list(set(matches))

    # Display results
    if unique_urls:
        print(f"✅ Found {len(unique_urls)} instance(s) of the URL:\n")
        for url in unique_urls:
            print(f"{url}\n")
    else:
        print("⚠️ URL not found in this story.")

else:
    print(f"❌ Request failed with status code {story_req.status_code}")
    print(story_req.text)
