from django.contrib import admin
from .models import Exam, ExamQuestion, FullExamSubmission

# This allows us to add ExamQuestions directly on the same page as the Exam
class ExamQuestionInline(admin.StackedInline):
    model = ExamQuestion
    extra = 1

class ExamAdmin(admin.ModelAdmin):
    inlines = [ExamQuestionInline]
    list_display = ('title', 'created_at')

class FullExamSubmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'student_name', 'exam', 'total_score', 'submission_date')
    list_filter = ('exam', 'submission_date')
    readonly_fields = ('submission_date', 'total_score', 'detailed_results')

# Register the new models
admin.site.register(Exam, ExamAdmin)
admin.site.register(FullExamSubmission, FullExamSubmissionAdmin)