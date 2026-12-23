from django.test import TestCase, Client
from django.urls import reverse
from .models import Student, Teacher


class StudentLoginTests(TestCase):
    """Test cases for student login validation"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.login_url = reverse('student_login')
        
        # Create a test student
        self.student = Student.objects.create(
            name='John Doe',
            email='john@example.com',
            password='correctpassword123',
            gender='M',
            domain='Web Development'
        )
    
    def test_student_login_page_loads(self):
        """Test that login page loads successfully"""
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
    
    def test_student_login_with_correct_credentials(self):
        """Test successful login with correct email and password"""
        response = self.client.post(self.login_url, {
            'email': 'john@example.com',
            'password': 'correctpassword123'
        })
        
        # Should redirect to student dashboard
        self.assertRedirects(response, '/student/dashboard/')
        
        # Check session contains student email
        self.assertEqual(self.client.session['student_email'], 'john@example.com')
    
    def test_student_login_with_incorrect_password(self):
        """Test login fails with correct email but incorrect password"""
        response = self.client.post(self.login_url, {
            'email': 'john@example.com',
            'password': 'wrongpassword'
        })
        
        # Should NOT redirect (stay on login page)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
        
        # Should display error message
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Incorrect password. Please try again.')
        
        # Session should NOT contain student email
        self.assertNotIn('student_email', self.client.session)
    
    def test_student_login_with_nonexistent_email(self):
        """Test login fails with email that doesn't exist"""
        response = self.client.post(self.login_url, {
            'email': 'nonexistent@example.com',
            'password': 'anypassword'
        })
        
        # Should NOT redirect (stay on login page)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
        
        # Should display error message
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Email not found. Please register first.')
        
        # Session should NOT contain student email
        self.assertNotIn('student_email', self.client.session)
    
    def test_student_login_with_empty_fields(self):
        """Test login with empty email or password"""
        response = self.client.post(self.login_url, {
            'email': '',
            'password': ''
        })
        
        # Should show error for email not found (empty email won't match)
        self.assertEqual(response.status_code, 200)
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Email not found. Please register first.')


class TeacherLoginTests(TestCase):
    """Test cases for teacher login validation"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.login_url = reverse('teacher_login')
        
        # Create a test teacher
        self.teacher = Teacher.objects.create(
            name='Jane Smith',
            email='jane@example.com',
            password='teacherpass123',
            gender='F'
        )
    
    def test_teacher_login_page_loads(self):
        """Test that login page loads successfully"""
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
    
    def test_teacher_login_with_correct_credentials(self):
        """Test successful login with correct email and password"""
        response = self.client.post(self.login_url, {
            'email': 'jane@example.com',
            'password': 'teacherpass123'
        })
        
        # Should redirect to teacher dashboard
        self.assertRedirects(response, '/teacher/dashboard/')
        
        # Check session contains teacher email
        self.assertEqual(self.client.session['teacher_email'], 'jane@example.com')
    
    def test_teacher_login_with_incorrect_password(self):
        """Test login fails with correct email but incorrect password"""
        response = self.client.post(self.login_url, {
            'email': 'jane@example.com',
            'password': 'wrongpassword'
        })
        
        # Should NOT redirect (stay on login page)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
        
        # Should display error message
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Incorrect password. Please try again.')
        
        # Session should NOT contain teacher email
        self.assertNotIn('teacher_email', self.client.session)
    
    def test_teacher_login_with_nonexistent_email(self):
        """Test login fails with email that doesn't exist"""
        response = self.client.post(self.login_url, {
            'email': 'nonexistent@example.com',
            'password': 'anypassword'
        })
        
        # Should NOT redirect (stay on login page)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
        
        # Should display error message
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'Email not found. Please register first.')
        
        # Session should NOT contain teacher email
        self.assertNotIn('teacher_email', self.client.session)
