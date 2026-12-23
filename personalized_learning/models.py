from django.db import models
from accounts.models import Student  # Import your Student model

class LearningPath(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    recommended_topics = models.TextField()  # JSON or comma-separated topics
    progress = models.IntegerField(default=0)  # 0-100%
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Path for {self.student.name} - {self.progress}%"

class PerformanceLog(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    topic = models.CharField(max_length=100)
    score = models.IntegerField()  # e.g., 80 (out of 100)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.name} - {self.topic} - {self.score}%"