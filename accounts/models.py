from django.db import models

# accounts/models.py
class Student(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)  # In real project → use hashed passwords!
    gender = models.CharField(max_length=20)
    domain = models.CharField(max_length=100)   # e.g., "Web Development", "Python", "Data Science"
    # ... other fields

class Teacher(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)
    gender = models.CharField(max_length=10)


