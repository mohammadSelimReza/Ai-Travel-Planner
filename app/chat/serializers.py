from rest_framework import serializers

from .models import ChatModel, Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "session", "text", "response", "timestamp", "full_response"]

class ChatModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatModel
        fields = [
            "id",
            "session_name",
            "created_at",
        ]

        
