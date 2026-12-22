from django.contrib import admin
from . import views
from django.urls import path, include

admin.site.site_header = "CommAI Admin Panel"   
admin.site.site_title = "CommAI"            
admin.site.index_title = "Welcome to CommAI"  

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('app.urls')),  
    path('ask', views.ask, name = 'ask'),
    path('services/text_interaction/', views.text_interaction, name='text_interaction'),
    
    path('docs/', views.documentation, name='documentation'),
    path('submit_conversation/', views.submit_conversation, name='submit_conversation'),
    path('results/', views.results, name='results'),

    path('services/speech_interaction/', views.speech_interaction, name='speech_interaction'),
    path('services/daily_tasks/', views.daily_tasks, name='daily_tasks'),
    path('activities/', include('activities.urls')),
    path('contactus/contactus/', views.contactus, name='contactus'),
]
