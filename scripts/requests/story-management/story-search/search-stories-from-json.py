#!/usr/bin/env python3

import os
import re
import requests
import json
import sys

# Define API credentials
DOMAIN = "data.ny.gov"
API_KEY = os.environ.get("API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")

def search_story_for_string(domain, uid, api_key, api_secret, search_string):
    """
    Fetch a story's draft content and search for a string.
    Returns tuple of (match_count, error_message)
    """
    # Remove :draft suffix if present, we'll try draft endpoint
    base_uid = uid.split(':')[0]

    # Try draft endpoint first (like story-url-search.py)
    url = f"https://{domain}/stories/api/v1/stories/{base_uid}/drafts/latest"

    try:
        response = requests.get(url, auth=(api_key, api_secret), timeout=30)

        if response.status_code == 200:
            story_json = response.json()
            # Convert JSON to string for searching (like story-url-search.py)
            content_str = str(story_json)

            # Find all matches (case-insensitive)
            matches = re.findall(re.escape(search_string), content_str, flags=re.IGNORECASE)
            return (len(matches), None)
        else:
            return (None, f"Status {response.status_code}")

    except requests.exceptions.RequestException as e:
        return (None, f"Request error: {str(e)[:50]}")

def main():
    # Read JSON from file or stdin
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'r') as f:
            stories_data = json.load(f)
    else:
        print("Reading JSON from stdin...")
        stories_data = json.load(sys.stdin)

    search_string = "submit-app"

    print("=" * 70)
    print(f"Searching for: {search_string}")
    print("=" * 70)
    print()

    print(f"Total stories in JSON: {len(stories_data)}")
    print(f"🔎 Searching stories for '{search_string}'...\n")

    matches_found = []
    errors = []
    searched = 0

    for i, story in enumerate(stories_data, 1):
        uid = story.get('uid', 'unknown')
        name = story.get('name', 'Untitled')

        # Show progress
        if i % 10 == 0 or i == 1:
            print(f"  Progress: {i}/{len(stories_data)} stories searched...", flush=True)

        match_count, error = search_story_for_string(
            DOMAIN, uid, API_KEY, API_SECRET, search_string
        )

        if error:
            errors.append({'uid': uid, 'name': name, 'error': error})
        elif match_count and match_count > 0:
            matches_found.append({
                'uid': uid,
                'name': name,
                'match_count': match_count,
                'url': story.get('url', f'https://{DOMAIN}/stories/s/{uid.split(":")[0]}')
            })

        searched += 1

    # Display results
    print("\n" + "=" * 70)
    print("SEARCH RESULTS")
    print("=" * 70)
    print()

    if matches_found:
        print(f"✅ Found '{search_string}' in {len(matches_found)} stories:\n")

        for match in matches_found:
            print(f"UID: {match['uid']}")
            print(f"Title: {match['name']}")
            print(f"Matches: {match['match_count']}")
            print(f"URL: {match['url']}")
            print()
    else:
        print(f"⚠️ String '{search_string}' not found in any stories")

    if errors:
        print(f"\n⚠️ {len(errors)} stories could not be accessed:")
        for err in errors[:10]:  # Show first 10 errors
            print(f"  {err['uid']}: {err['error']}")
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more")

    print(f"\nTotal searched: {searched} stories")
    print(f"Stories with matches: {len(matches_found)}")
    print(f"Stories with errors: {len(errors)}")

if __name__ == "__main__":
    main()
