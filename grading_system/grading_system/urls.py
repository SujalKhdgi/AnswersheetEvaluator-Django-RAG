from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # This line connects all the routes we defined in evaluator/urls.py
    path('', include('evaluator.urls')), 
]

# This is crucial for handling image uploads in Django during development.
# It tells Django where to find the 'answer_image' files when you try to view them.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)