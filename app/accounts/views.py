from datetime import timedelta

from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes,parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
import cloudinary.uploader
from .models import CustomUser
from .serializers import CustomRegisterSerializer
from app.booking.serializers import UserSubscriptionSerializer
from .utilis import generate_otp

# REGISTER API
class CustomRegisterView(generics.CreateAPIView):
    serializer_class = CustomRegisterSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
            user = serializer.save()

            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)

            return Response({
                "message": "Registration successful",
                "access": access_token,
                "refresh": refresh_token,
                "user": {
                    "pk": user.pk,
                    "email": user.email,
                    "full_name": user.full_name
                },
                "error": None
            }, status=status.HTTP_201_CREATED)

        except ValidationError as e:
            return Response({
                "message": "Registration failed",
                "error": e.detail
            }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def login_api(request):
    email = request.data.get("email")
    password = request.data.get("password")

    if not email or not password:
        return Response({"message": None, "error": "Email and password are required."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = CustomUser.objects.get(email=email)
        if not user.check_password(password):
            return Response({"message": None, "error": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        return Response({
            "message": "Login successful",
            "access": access_token,
            "refresh": refresh_token,
            "user": {
                "pk": user.pk,
                "email": user.email,
                "full_name": user.full_name
            },
            "error": None
        }, status=status.HTTP_200_OK)

    except CustomUser.DoesNotExist:
        return Response({"message": None, "error": "User not found."}, status=status.HTTP_404_NOT_FOUND)
# GENERATE OTP
@api_view(['POST'])
def generate_otp_api(request):
    email = request.data.get("email")

    if not email:
        return Response({"message": None, "error": "Email is required."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = CustomUser.objects.get(email=email)
        otp = generate_otp()
        user.otp = otp
        user.otp_created_at = timezone.now()

        # Email content
        subject = "🔐 Your OTP Code"
        body_text = f"Your OTP is: {otp}"
        body_html = render_to_string('send_otp.html', {'otp': otp})

        try:
            email_msg = EmailMultiAlternatives(subject=subject, body=body_text, to=[user.email])
            email_msg.attach_alternative(body_html, "text/html")
            email_msg.send()
        except Exception as e:
            return Response({"message": None, "error": f"Failed to send email: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        user.save()
        return Response({"message": "OTP sent to your email successfully.", "error": None}, status=status.HTTP_200_OK)

    except CustomUser.DoesNotExist:
        return Response({"message": None, "error": "No user found with this email."}, status=status.HTTP_404_NOT_FOUND)

# VERIFY OTP
@api_view(['POST'])
def verify_otp(request):
    email = request.data.get("email")
    otp = request.data.get("otp")

    if not email or not otp:
        return Response({"message": None, "error": "Email and OTP are required."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = CustomUser.objects.get(email=email)

        if not user.otp:
            return Response({"message": None, "error": "No OTP found. Please request one."}, status=status.HTTP_400_BAD_REQUEST)

        if user.otp != otp:
            return Response({"message": None, "error": "OTP mismatch. Try again."}, status=status.HTTP_400_BAD_REQUEST)

        if not user.otp_created_at or timezone.now() > user.otp_created_at + timedelta(minutes=10):
            user.otp = None
            user.otp_created_at = None
            user.save()
            return Response({"message": None, "error": "OTP has expired. Please request a new one."}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"message": "OTP verified successfully!", "error": None,"stauts":status.HTTP_200_OK}, status=status.HTTP_200_OK)

    except CustomUser.DoesNotExist:
        return Response({"message": None, "error": "No user found with this email."}, status=status.HTTP_404_NOT_FOUND)

# CHANGE PASSWORD
@api_view(['POST'])
def change_password(request):
    email = request.data.get("email")
    otp = request.data.get("otp")
    new_password = request.data.get("password")

    if not email or not otp or not new_password:
        return Response({"message": None, "error": "Email, OTP, and password are required."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = CustomUser.objects.get(email=email, otp=otp)

        if not user.otp_created_at or timezone.now() > user.otp_created_at + timedelta(minutes=10):
            return Response({"message": None, "error": "OTP has expired."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.otp = None
        user.otp_created_at = None
        user.save()

        return Response({"message": "Password changed successfully.", "error": None}, status=status.HTTP_200_OK)

    except CustomUser.DoesNotExist:
        return Response({"message": None, "error": "Invalid email or OTP."}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        return Response({"message": None, "error": f"An unexpected error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def update_password(request):
    user = request.user
    old_password = request.data.get("old_password")
    new_password = request.data.get("new_password")

    if not old_password or not new_password:
        return Response(
            {"message": None, "error": "Both old and new passwords are required."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not user.check_password(old_password):
        return Response(
            {"message": None, "error": "Current password is incorrect."},
            status=status.HTTP_400_BAD_REQUEST
        )

    user.set_password(new_password)
    user.save()

    return Response(
        {"message": "Your password has been updated successfully.", "error": None},
        status=status.HTTP_200_OK
    )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_data(request):
    user = request.user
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

@api_view(['PUT'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def update_profile(request):
    user = request.user

    update_name = request.data.get("name")
    image = request.FILES.get("image")
    print(image)
    if update_name:
        user.full_name = update_name
        if " " in update_name:
            first, last = update_name.split(" ", 1)
            user.first_name = first
            user.last_name = last
        else:
            user.first_name = update_name
            user.last_name = ""

    if image:
        if user.profile.images:
            public_id = user.profile.images.public_id
            cloudinary.uploader.destroy(public_id)
        user.profile.images = image

    user.profile.save()
    user.save()

    return Response({
        "message": "Profile updated successfully",
        "error": None,
    }, status=status.HTTP_200_OK)

# Social Login:
class CustomGoogleOAuth2Client(OAuth2Client):
    def __init__(
        self,
        request,
        consumer_key,
        consumer_secret,
        access_token_method,
        access_token_url,
        callback_url,
        _scope,  # This is fix for incompatibility between django-allauth==65.3.1 and dj-rest-auth==7.0.1
        scope_delimiter=" ",
        headers=None,
        basic_auth=False,
    ):
        super().__init__(
            request,
            consumer_key,
            consumer_secret,
            access_token_method,
            access_token_url,
            callback_url,
            scope_delimiter,
            headers,
            basic_auth,
        )

class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    callback_url = settings.GOOGLE_OAUTH_CALLBACK_URL
    client_class = CustomGoogleOAuth2Client
 