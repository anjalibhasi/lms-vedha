from django.db import models

class Quiz(models.Model):
    title = models.CharField(max_length=200)
    topic = models.CharField(max_length=100, default='Front-End')
    is_exam = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # This line makes the field optional → fixes NOT NULL error
    user = models.ForeignKey(
        'auth.User',                        # or 'accounts.Student' if custom
        on_delete=models.SET_NULL,
        null=True,                          # ← critical
        blank=True,
        related_name='quizzes'
    )

    def __str__(self):
        return f"{'Exam' if self.is_exam else 'Quiz'}: {self.title}"


class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    option_a = models.CharField(max_length=200)
    option_b = models.CharField(max_length=200)
    option_c = models.CharField(max_length=200)
    option_d = models.CharField(max_length=200)
    correct_option = models.CharField(max_length=1, choices=[('A','A'), ('B','B'), ('C','C'), ('D','D')])

    def __str__(self):
        return self.text[:50]


class StudentAnswer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_option = models.CharField(max_length=10, default='N/A')
    is_correct = models.BooleanField(default=False)
    student_email = models.CharField(max_length=255)


class Score(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    student_email = models.CharField(max_length=255)
    score = models.IntegerField()
    total_questions = models.IntegerField()
    completed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student_email} - {self.quiz.title} - {self.score}/{self.total_questions}"