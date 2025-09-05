from rest_framework import serializers

from .models import PakageModel, PakageModelPlan,BookCustomPlan,TermsaAndPolicy
from app.accounts.models import CustomUser
from datetime import timedelta,date
class UserManagementSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    package_type = serializers.SerializerMethodField()

    def get_image(self, obj):
        if obj.profile.images:
            return obj.profile.images.url
        return None

    def get_package_type(self, obj):
        # Query for the active subscription
        active_package = obj.package.filter(is_active=True).first()  # Get the first active subscription
        print("===================================")
        print("Active package:", active_package)
        if active_package:
            return active_package.package_type
        return "Free"

    class Meta:
        model = CustomUser
        fields = ['user_id', 'image', 'first_name', 'last_name', 'package_type', 'email']

class User_booking_view(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    pakage = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    start_date = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()
    def get_image(self, obj):
        if obj.pakage.image:
            return obj.pakage.image.url
        return None
    def get_user(self,obj):
        return f"{obj.user.first_name} {obj.user.last_name}"
    def get_pakage(self,obj):
        return f"{obj.pakage.title}"
    def get_start_date(self,obj):
        return obj.order_created.strftime("%Y-%m-%d")
    def get_end_date(self,obj):
        start_date = obj.order_created
        trip_days = 0
        plans = obj.pakage.plans.all()
        for plan in plans:
            trip_days += int(plan.day_no)
        end_date = start_date + timedelta(days=trip_days)
        return end_date.strftime("%Y-%m-%d")
    
    class Meta:
        model = BookCustomPlan
        fields = [
            "order_id",
            "user",
            "image",
            "pakage",
            "pending",
            "start_date",
            "end_date",
        ]

class PakagePlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = PakageModelPlan
        fields = ['day_no', 'plan_info']

class PakageSerializer(serializers.ModelSerializer):
    plans = PakagePlanSerializer(many=True, read_only=True)
    image = serializers.SerializerMethodField()
    start_date = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    
    def get_start_date(self, obj):
        # Tomorrow's date
        return (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")

    def get_end_date(self, obj):
        start_date = date.today() + timedelta(days=1)
        trip_days = 0

        # Safely get plans from related package
        plans = obj.plans.all()
        if plans:
            for plan in plans.all():
                try:
                    trip_days += int(plan.day_no)
                except (ValueError, TypeError):
                    continue

        end_date = start_date + timedelta(days=trip_days)
        return end_date.strftime("%Y-%m-%d")
    def get_image(self, obj):
        if obj.image:
            return obj.image.url
        return None
    class Meta:
        model = PakageModel
        fields = ['id','image','title', 'info', 'price','plans','start_date','end_date']
        
        
class TermsaAndPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = TermsaAndPolicy
        fields = "__all__"