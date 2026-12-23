from django.db import models
from accounts.models import Student, Teacher

class Course(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    domain = models.CharField(max_length=100)  # e.g., "Python Programming", "Web Development"
    difficulty = models.CharField(max_length=20, choices=[
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ])
    estimated_duration = models.CharField(max_length=50, blank=True)  # e.g., "4 weeks"
    created_by = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=False)

    def __str__(self):
        return self.title

class CourseModule(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    ai_generated = models.BooleanField(default=False)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.course.title} - {self.title}"

class CourseMaterial(models.Model):
    module = models.ForeignKey(CourseModule, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=200)
    material_type = models.CharField(max_length=20, choices=[
        ('pdf', 'PDF Notes'),
        ('video', 'Video Link'),
        ('link', 'External Link'),
        ('text', 'Text Content'),
        ('code', 'Code Snippet'),
    ])
    content = models.TextField(blank=True)  # For links, text, code
    file = models.FileField(upload_to='course_materials/', blank=True, null=True)  # For PDFs, images
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']
        

    def __str__(self):
        return f"{self.module.title} - {self.title}"

class Enrollment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed = models.BooleanField(default=False)
    progress = models.FloatField(default=0.0)  # 0.0 - 100.0%

    class Meta:
        unique_together = ['student', 'course']

    def __str__(self):
        return f"{self.student.name} enrolled in {self.course.title}"

class Certificate(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE)
    certificate_id = models.CharField(max_length=50, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    grade = models.CharField(max_length=2, choices=[
        ('A+', 'A+'),
        ('A', 'A'),
        ('B+', 'B+'),
        ('B', 'B'),
        ('C+', 'C+'),
        ('C', 'C'),
        ('D', 'D'),
        ('F', 'F'),
    ], default='A')

    class Meta:
        unique_together = ['student', 'course']

    def __str__(self):
        return f"Certificate for {self.student.name} - {self.course.title}"

    def save(self, *args, **kwargs):
        if not self.certificate_id:
            # Generate unique certificate ID
            import uuid
            self.certificate_id = f"CERT-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)