from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Profile

User = get_user_model()
class ProfileSerializer(serializers.ModelSerializer):
	class Meta:
		model = Profile
		fields = "__all__"
class UserSerializer(serializers.ModelSerializer):
    city = serializers.SerializerMethodField()
    
    def get_city(self,obj):
        return obj.profile.city
    class Meta:
        model = User
        fields = ['user_id','username','first_name','last_name','email','city']

class CustomRegisterSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ['full_name', 'email', 'password']

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("An account already exists with this email.")
        return value

    def create(self, validated_data):
        full_name = validated_data.pop("full_name", "").strip()
        email = validated_data.get("email")
        password = validated_data.get("password")

        first_name, last_name = "", ""
        if full_name:
            if " " in full_name:
                first_name, last_name = full_name.split(" ", 1)
            else:
                first_name = full_name
        username = email.split("@")[0]  

        user = User.objects.create(
            email=email,
            full_name=full_name,
            first_name=first_name,
            last_name=last_name,
            username=username
        )
        user.set_password(password)
        user.save()
        return user
