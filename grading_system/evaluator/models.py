from django.db import models

class Exam(models.Model):
    title = models.CharField(max_length=200, help_text="e.g., Midterm: Database Management")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class ExamQuestion(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
    question_number = models.IntegerField(help_text="e.g., 1, 2, 3")
    question_text = models.TextField()
    total_marks = models.FloatField()
    acceptable_answers = models.JSONField(default=list)
    rubric = models.JSONField(default=list)

class FullExamSubmission(models.Model):
    student_name = models.CharField(max_length=100)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    submission_date = models.DateTimeField(auto_now_add=True)
    
    # We will store the full array of results as JSON so we don't need dozens of rows
    total_score = models.FloatField(blank=True, null=True)
    detailed_results = models.JSONField(default=list, blank=True, help_text="Stores the AI evaluation for every question")