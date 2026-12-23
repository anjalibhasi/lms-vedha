from django.db import models
from accounts.models import Student

class StudentProgress(models.Model):
    student = models.OneToOneField(Student, on_delete=models.CASCADE)
    overall_progress = models.FloatField(default=0.0)  # 0.0 to 100.0
    total_quizzes_taken = models.PositiveIntegerField(default=0)
    total_score_points = models.PositiveIntegerField(default=0)   # sum of raw scores
    total_possible_points = models.PositiveIntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    def update_progress(self):
        if self.total_possible_points > 0:
            self.overall_progress = round((self.total_score_points / self.total_possible_points) * 100, 1)
        else:
            self.overall_progress = 0.0
        self.save()

    def __str__(self):
        return f"{self.student.name} - {self.overall_progress}% progress"


class SubjectProgress(models.Model):
    progress = models.ForeignKey(StudentProgress, on_delete=models.CASCADE, related_name='subject_progress')
    subject = models.CharField(max_length=150)  # e.g., "Python Programming", "Web Development"
    average_score = models.FloatField(default=0.0)  # 0–100
    quizzes_taken = models.PositiveIntegerField(default=0)
    last_attempt = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.subject} - {self.average_score}%"