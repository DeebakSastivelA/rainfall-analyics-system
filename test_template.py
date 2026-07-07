from django.template import Template, Context
import os, django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rainfall_dashboard.settings')
django.setup()

template = Template("""
{% widthratio z_score 2 100 %}
""")
try:
    rendered = template.render(Context({'z_score': 1.5}))
    print("SUCCESS: ", rendered)
except Exception as e:
    print("ERROR rendering:", e)
