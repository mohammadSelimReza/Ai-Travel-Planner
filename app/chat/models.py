from django.db import models

from app.accounts.models import CustomUser
from django.db.models import JSONField

# Create your models here.
class ChatModel(models.Model):
    id = models.AutoField(primary_key=True)
    session_name = models.CharField(max_length=100)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    travel_summary = models.JSONField(null=True, blank=True)  # Store travel summary
    itinerary = models.JSONField(null=True, blank=True)       # Store full itinerary
    
    def message_list(self):
        return Message.objects.filter(session=self).order_by('timestamp')

    def __str__(self):
        return f"{self.id} - {self.user.username}"
    

class Message(models.Model):
    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(ChatModel,on_delete=models.CASCADE)
    text = models.TextField()
    response = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    full_response = models.JSONField(null=True, blank=True)
    def __str__(self):
        return f"Message #{self.id} - Session: {self.session.id}, User: {self.session.user.username}"
    
    