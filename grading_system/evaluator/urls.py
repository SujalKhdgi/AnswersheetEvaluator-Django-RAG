from django.urls import path
from . import views

urlpatterns = [
    # Updated to point to our new Full Exam endpoints
    path('api/create-full-exam/', views.create_full_exam, name='create_full_exam'),
    path('api/submit-full-exam/', views.submit_full_exam, name='submit_full_exam'),
]