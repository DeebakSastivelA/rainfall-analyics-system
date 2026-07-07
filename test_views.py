import os
import django
from django.test import Client

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rainfall_dashboard.settings')
django.setup()

client = Client()
endpoints = [
    '/dashboard/',
    '/trends/',
    '/flood-analysis/',
    '/reports/',
    '/map/',
    '/reports/?format=csv'
]

for url in endpoints:
    try:
        response = client.get(url)
        print(f"[{response.status_code}] {url}")
        if response.status_code == 500:
            print("ERROR on", url)
    except Exception as e:
        print(f"Exception on {url}: {e}")
        import traceback
        traceback.print_exc()
