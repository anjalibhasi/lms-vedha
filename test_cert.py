import os
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
django.setup()

from courses.models import Certificate
from django.test import RequestFactory
from courses.views import download_certificate

# Get certificate
cert = Certificate.objects.first()
print(f'Certificate ID: {cert.certificate_id}')

# Create a mock request
factory = RequestFactory()
request = factory.get(f'/student/certificates/{cert.certificate_id}/download/')
request.session = {'student_email': 'anjalibhasi2003@gmail.com'}

# Call the view
try:
    response = download_certificate(request, cert.certificate_id)
    print('download_certificate view called successfully')
    print(f'Response status: {response.status_code}')
    print(f'Content type: {response.get("Content-Type")}')
    print(f'Content disposition: {response.get("Content-Disposition")}')
except Exception as e:
    print(f'Error: {e}')