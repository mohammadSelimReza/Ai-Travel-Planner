from rest_framework.decorators import api_view,parser_classes,permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from app.accounts.models import CustomUser
from app.admin_app.serializers import UserManagementSerializer,User_booking_view,TermsaAndPolicySerializer
from app.admin_app.models import PakageModel, PakageModelPlan,BookCustomPlan,TermsaAndPolicy
from app.booking.models import UserSubscriptionModel,SubscriptionModel,Total_revenue
from app.booking.serializers import UserSubscriptionSerializer
from app.admin_app.serializers import PakageSerializer
from rest_framework.permissions import IsAuthenticated
import json
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth,ExtractYear
from datetime import datetime
import calendar
from django.db import models
# Create your views here.
@api_view(['GET', 'DELETE'])
def user_management(request, id=None):
    user = request.user
    if not user.is_staff:
        return Response({'error': 'You are not allowed to perform this action'}, status=403)

    if request.method == 'GET':
        package_type = request.GET.get('package_type')
        print("Filter:", package_type)

        users = CustomUser.objects.all()

        if package_type == "Free":
            users = users.filter(
                models.Q(package__package_type="Free")
            )
        elif package_type in ["Monthly", "Yearly"]:
            users = users.filter(package__package_type=package_type, package__is_active=True)
        elif package_type:
            return Response({'error': 'Invalid package type'}, status=400)

        serializer = UserManagementSerializer(users, many=True)
        return Response(serializer.data)

    if request.method == 'DELETE':
        try:
            user_to_delete = CustomUser.objects.get(user_id=id)
            user_to_delete.delete()
            return Response({'message': 'User deleted'})
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)
    
    
@api_view(['GET','POST'])
@parser_classes([MultiPartParser, FormParser])
def create_pakage(request):
    if request.method == "GET":
        pakages = PakageModel.objects.all()
        serializer = PakageSerializer(pakages,many=True)
        return Response(serializer.data)
    if request.method == 'POST':
        user = request.user
        if user.is_staff is True:
            image = request.FILES.get("image")
            title = request.data.get('title')
            info = request.data.get('info')
            price = request.data.get('price')
            plans_raw = request.data.get("plans")
            print(plans_raw)
            print(image)
            try:
                plans = json.loads(plans_raw)
            except json.JSONDecodeError:
                return Response({"error": "Invalid JSON for 'plans'"}, status=400)
            # print(image)
            pakage = PakageModel.objects.create(
                image=image,
                title = title,
                info = info,
                price = price, 
            )
            for plan in plans:
                PakageModelPlan.objects.create(
                    pakage_id = pakage,
                    day_no = plan['day_no'],
                    plan_info = plan['plan_info']
                )
            
            return Response({"message":"pakage created"})
        else:
            return Response({'error': 'you are not allowed to perform this action'}) 
    
    
@api_view(['GET','POST'])
def book_pakage(request):
    user = request.user
    if request.method == 'GET':
        if user.is_staff:
            status = request.GET.get('status')
            if status == "pending":
                bookings = BookCustomPlan.objects.filter(pending=True)
            elif status == "completed":
                bookings = BookCustomPlan.objects.filter(pending=False)
            else:
                bookings = BookCustomPlan.objects.all()
            serializer = User_booking_view(bookings, many=True)
            return Response(serializer.data)
    if request.method == 'POST':
        pakage = request.data.get('pakage_id')
        try:
            pakage = PakageModel.objects.get(id=pakage)
        except PakageModel.DoesNotExist:
            return Response({"error": "Pakage not found"}, status=404)
@api_view(['POST'])
def book_confirm(request):
    user = request.user
    if request.method == 'POST':
        if user.is_staff:
            order_id = request.data.get('order_id')
            try:
                booking = BookCustomPlan.objects.get(order_id=order_id)
                booking.pending = False
                booking.save()
                return Response({"message": "Booking confirmed"})
            except BookCustomPlan.DoesNotExist:
                return Response({"error": "Booking not found"}, status=404)

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def pakage_details_view(request,id):
    if request.method == 'GET':
        pakage = PakageModel.objects.get(id=id)
        serializer = PakageSerializer(pakage)
        return Response(serializer.data)


@api_view(['GET', 'POST', 'PUT'])
def terms_policy_views(request):
    user = request.user

    if request.method == 'GET':
        terms_policy = TermsaAndPolicy.objects.last()  # Only the latest one
        if not terms_policy:
            return Response({"message": "No terms and policies found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = TermsaAndPolicySerializer(terms_policy)
        return Response(serializer.data)

    elif request.method == 'POST':
        serializer = TermsaAndPolicySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'PUT':
        try:
            obj = TermsaAndPolicy.objects.last()
        except TermsaAndPolicy.DoesNotExist:
            return Response({"message": "No policy found to update"}, status=status.HTTP_404_NOT_FOUND)

        serializer = TermsaAndPolicySerializer(obj, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@api_view(['GET'])
def get_dashboard_data(request):
    try:
        # Count distinct users with subscriptions
        total_users = UserSubscriptionModel.objects.values('user').distinct().count()
        total_packages = SubscriptionModel.objects.count()  # Fixed typo: PakageModel -> SubscriptionModel
        total_bookings = BookCustomPlan.objects.count()
        total_revenue_obj = Total_revenue.objects.get(id=1) 
        # Get distinct years, excluding null dates
        years = (
            UserSubscriptionModel.objects
            .filter(package_start_date__isnull=False)
            .annotate(year=ExtractYear('package_start_date'))
            .values('year')
            .distinct()
            .order_by('year')
        )
        years_list = [str(year['year']) for year in years if year['year']]

        # Group subscriptions by year and month
        subscriptions_by_month = (
            UserSubscriptionModel.objects
            .filter(package_start_date__isnull=False)
            .annotate(
                year=ExtractYear('package_start_date'),
                month=TruncMonth('package_start_date')
            )
            .values('year', 'month')
            .annotate(
                count=Count('id'),
                total_amount=Sum('package_amount')
            )
            .order_by('year', 'month')
        )

        # Initialize data structures
        month_names = list(calendar.month_name)[1:13]  # ['January', 'February', ..., 'December']
        subscriber_growth = {year: {month: 0 for month in month_names} for year in years_list}
        revenue_growth = {year: {month: 0 for month in month_names} for year in years_list}

        # Populate data
        for entry in subscriptions_by_month:
            year = str(entry['year'])
            month_name = calendar.month_name[entry['month'].month]
            subscriber_growth[year][month_name] = entry['count']
            revenue_growth[year][month_name] = float(entry['total_amount'] or 0)

        data = {
            "total_users": total_users,
            "total_packages": total_packages,  # Fixed typo: total_pakages -> total_packages
            "total_bookings": total_bookings,
            "total_revenue": total_revenue_obj.total_revenue,
            "subscriber_growth": subscriber_growth,
            "revenue_growth": revenue_growth,
            "years": years_list,
        }
        return Response(data)

    except Exception as e:
        return Response({"error": str(e)}, status=500)
    
    
@api_view(['GET'])
def user_details_view(request):
    user = request.user
    if user.is_staff is not True:
        return Response({'error': 'You are not allowed to perform this action'}, status=403)
    if request.method == 'GET':
        user_id = request.query_params.get('user_id')
        user = CustomUser.objects.get(user_id=user_id)
        serializer = UserManagementSerializer(user)
        # return Response(serializer.data)
        profile = user.profile
        subscription = user.package.filter(is_active=True).first()
        serializer = UserSubscriptionSerializer(subscription)
        return Response({
            "user": {
                "id": user.user_id,
                "full_name": user.full_name,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
            },
            "profile": {
                "image_url": profile.images.url if profile.images else None,
                "subs_active":profile.subs_active
                # Add more profile fields as needed
            },
            "subscription":serializer.data
        }, status=status.HTTP_200_OK)