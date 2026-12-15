#!/usr/bin/env python3
import requests
import sys
import os
import importlib.util
import json

spec = importlib.util.spec_from_file_location(
    'auth_script',
    os.path.join(os.path.dirname(__file__), '..', 'remove-roles', 'auth-script.py')
)
auth_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth_module)
SocrataAuth = auth_module.SocrataAuth

domain = 'tyler-edp.demo.socrata.com'
dataset_id = 'a43z-7evg'

auth = SocrataAuth(domain, verbose=False)
cookie_string = auth.get_cookies()

headers = {'Cookie': cookie_string}

# Get dataset metadata
url = f'https://{domain}/api/views/{dataset_id}.json'
response = requests.get(url, headers=headers)

if response.status_code == 200:
    data = response.json()
    print('Dataset columns:')
    print(f"{'Field Name':<30} | {'Display Name':<30} | {'Type':<15}")
    print("-" * 80)
    for col in data.get('columns', []):
        field_name = col.get('fieldName', 'N/A')
        display_name = col.get('name', 'N/A')
        data_type = col.get('dataTypeName', 'unknown')
        print(f"{field_name:<30} | {display_name:<30} | {data_type:<15}")
else:
    print(f'Error: {response.status_code}')
    print(response.text[:500])
