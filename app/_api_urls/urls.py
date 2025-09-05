from django.urls import include, path

from app.accounts import views as account_views
from app.admin_app import views as admin_views
from app.booking import views as booking_views
from app.chat.views import chat_history, list_sessions, send_message

urlpatterns = [
    path("auth/", include("dj_rest_auth.urls")),
    path('auth/register/', account_views.CustomRegisterView.as_view(), name='custom-register'),
    path('auth/user/login/', account_views.login_api, name='custom-register'),
    path("auth/generate-otp/",account_views.generate_otp_api),
    path("auth/verify-otp/",account_views.verify_otp),
    path("auth/change-password/",account_views.change_password),
    path("auth/google/", account_views.GoogleLogin.as_view(), name="google_login"),
    path("user/profile/",account_views.user_data),
    path("user/update-profile/",account_views.update_profile),
    # 
    # 
    # 
    path("message-request/",booking_views.contact_us),
    # 
    path("admin/user/",admin_views.user_management),
    path("admin/user/delete/<str:id>/",admin_views.user_management),
    # 
    path("admin/pakage/view/",admin_views.create_pakage),
    path("admin/pakage/create/",admin_views.create_pakage),
    path("admin/user/details/view/",admin_views.user_details_view),
    path("custom/pakage/detail/<str:id>/",admin_views.pakage_details_view), #new
    path('subscription/list/', booking_views.subscription_list_create, name='subscription_list_create'),
    path('subscription/', booking_views.subscription_update, name='subscription-update'),
    # path("admin/subs/update/<str:id>/",admin_views.subscription_detail), #new
    path("terms-and-policy/",admin_views.terms_policy_views), #new
    path("contact-us/",booking_views.contact_us), #new
    # 
    path('chat/send/', send_message, name='send_message'),
    path('chat/send/<int:id>/', send_message, name='send_message'),
    path('chat/session/list/',list_sessions),
    path('chat/history/<int:session_id>/', chat_history, name='chat_history'),
    # 
    path('search-hotels/', booking_views.get_hotel_info, name='search-hotels'),
    # 
    path("stripe/payment/",booking_views.CreateStripeSessionView.as_view()),
    path('webhook/', booking_views.stripe_webhook, name='stripe-webhook'),
    
    # 
    path("booking/", admin_views.book_pakage),
    path("booking/confirmation/", admin_views.book_confirm),
    path("dashboard/",admin_views.get_dashboard_data),

]
