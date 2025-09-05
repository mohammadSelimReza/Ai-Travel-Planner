
import logging
import requests
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import SubscriptionModel,UserSubscriptionModel,Total_revenue
from app.admin_app.models import PakageModel,BookCustomPlan
from app.accounts.models import CustomUser
from datetime import  timedelta,date
from django.utils import timezone
from .serializers import SubscriptionSerializer
import stripe
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from decimal import Decimal
stripe.api_key = settings.STRIPE_SECRET_KEY
class CreateStripeSessionView(APIView):
    def post(self, request):
        # Check if user is authenticated
        if not request.user.is_authenticated:
            return Response({"message": "Authentication required"}, status=status.HTTP_401_UNAUTHORIZED)

        package_type = request.data.get("package_type")
        payment_for = request.data.get("payment_for")
        user = request.user

        if payment_for == "subscription":
            try:
                # Validate package_type
               
                # Query UserSubscriptionModel to get user-specific subscription
                subscription = SubscriptionModel.objects.filter(id=package_type).first()

                # Validate package_amount
                if not isinstance(subscription.package_amount, int) or subscription.package_amount <= 0:
                    return Response({"message": "Invalid package amount"}, status=status.HTTP_400_BAD_REQUEST)

                price_in_cents = subscription.package_amount * 100

                checkout_session = stripe.checkout.Session.create(
                    payment_method_types=["card"],
                    line_items=[{
                        "price_data": {
                            "currency": "usd",
                            "unit_amount": price_in_cents,
                            "product_data": {
                                "name": f"{subscription.package_type} Subscription",
                            },
                        },
                        "quantity": 1,
                    }],
                    mode="payment",
                    success_url=settings.STRIPE_SUCCESS_URL,
                    cancel_url=settings.STRIPE_CANCEL_URL,
                    metadata={
                        "user_id": str(user.user_id),  # Ensure string for Stripe compatibility
                        "package_type": package_type,
                        "payment_for": payment_for
                    }
                )
                return Response({"url": checkout_session.url})

            except UserSubscriptionModel.DoesNotExist:
                return Response({"message": "Subscription not found for this user"}, status=status.HTTP_404_NOT_FOUND)
            except stripe.error.StripeError as e:
                return Response({"message": f"Stripe error: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
            except Exception as e:
                return Response({"message": f"Server error: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        elif payment_for == "custom_tour":
            try:
                tour = PakageModel.objects.get(id=package_type)
                price_in_cents = int(tour.price) * 100
                checkout_session = stripe.checkout.Session.create(
                    payment_method_types=["card"],
                    line_items=[{
                        "price_data": {
                            "currency": "usd",
                            "unit_amount": price_in_cents,
                            "product_data": {
                                "name": f"Package: {tour.title}",
                            },
                        },
                        "quantity": 1,
                    }],
                    mode="payment",
                    success_url=settings.STRIPE_SUCCESS_URL,
                    cancel_url=settings.STRIPE_CANCEL_URL,
                    metadata={
                        "user_id": user.user_id,
                        "package_type": package_type,
                        "payment_for": payment_for,
                    }
                )
                return Response({"url": checkout_session.url})
            except PakageModel.DoesNotExist:
                return Response({"message": "Tour package not found"}, status=status.HTTP_404_NOT_FOUND)
            except ValueError as e:
                return Response({"message": "Invalid tour price"}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"message": "Invalid payment_for value"}, status=status.HTTP_400_BAD_REQUEST)

logger = logging.getLogger(__name__)

@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET  # Store in settings.py

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except (ValueError, stripe.error.SignatureVerificationError):
        logger.error(f"Invalid webhook payload: {str(e)}")
        return HttpResponse(status=400)

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        metadata = session.get('metadata', {})
        user_id = metadata.get('user_id')
        package_type_id = metadata.get('package_type')
        payment_for = metadata.get('payment_for')

        if not all([user_id, package_type_id, payment_for]):
            logger.error(f"Missing metadata: user_id={user_id}, package_type={package_type_id}, payment_for={payment_for}")
            return HttpResponse(status=400)
            print("Missing metadata: user_id, package_type, or payment_for")
            return HttpResponse(status=400)

        try:
            user = CustomUser.objects.get(user_id=user_id)
        except CustomUser.DoesNotExist:
            print(f"User not found: {user_id}")
            return HttpResponse(status=400)

        if payment_for == "subscription":
            try:
                # Assume package_type_id is the package_type string (e.g., "Monthly")
                subscription = SubscriptionModel.objects.get(id=package_type_id)
                logger.info(f"Processing subscription for user {user.user_id} with package type {subscription.package_type}")
                now = timezone.now().date()
                end_date = (
                    now + timedelta(days=30) if subscription.package_type == "Monthly"
                    else now + timedelta(days=365) if subscription.package_type == "Yearly"
                    else None
                )

                # Update or create UserSubscriptionModel
                UserSubscriptionModel.objects.filter(user=user).delete()  # Remove existing subscription
                UserSubscriptionModel.objects.create(
                    user=user,
                    package_type=subscription.package_type,
                    is_active=True,
                    package_start_date=now,
                    package_end_date=end_date,
                    package_amount=subscription.package_amount,
                )
                user.profile.subs_active = True
                user.profile.save()
                # ✅ Update total revenue globally
                total_revenue_obj, created = Total_revenue.objects.get_or_create(id=1)  # You can fix ID=1 or use another logic
                total_revenue_obj.total_revenue = Decimal(str(total_revenue_obj.total_revenue)) + Decimal(str(subscription.package_amount))
                total_revenue_obj.save()
                print(f"✅ Subscription created for user {user.user_id}")
            except SubscriptionModel.DoesNotExist:
                print(f"Subscription type not found: {package_type_id}")
                return HttpResponse(status=400)

        elif payment_for == "custom_tour":
            try:
                tour = PakageModel.objects.get(id=package_type_id)
                BookCustomPlan.objects.create(
                    user=user,
                    pakage=tour,
                    is_paid=True,
                    pending=True,
                    order_created=timezone.now(),
                )
                print(f"✅ Custom tour plan created for user {user.user_id}")
            except PakageModel.DoesNotExist:
                print(f"Tour package not found: {package_type_id}")
                return HttpResponse(status=400)

        else:
            print(f"Invalid payment_for value: {payment_for}")
            return HttpResponse(status=400)

    return HttpResponse(status=200)
@api_view(["POST"])
def contact_us(request):
    first_name = request.data.get("first_name")
    last_name = request.data.get("last_name")
    email = request.data.get("email")
    phone = request.data.get("phone")
    message = request.data.get("message")

    # Validate inputs
    if not all([first_name, last_name, email, message]):
        return Response(
            {"message": None, "error": "All fields except phone are required."},
            status=status.HTTP_400_BAD_REQUEST
        )

    context = {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone": phone or "N/A",
        "message": message,
    }

    subject = f"New message from {first_name} {last_name}"
    body_html = render_to_string('contact.html', context)

    try:
        email_msg = EmailMultiAlternatives(
            subject=subject,
            body=f"Message from {first_name} {last_name}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.EMAIL_HOST_USER]
        )
        email_msg.attach_alternative(body_html, "text/html")
        email_msg.send()
    except Exception as e:
        return Response(
            {"message": None, "error": f"Failed to send email: {str(e)}","status":status.HTTP_400_BAD_REQUEST},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    return Response(
        {"message": "Your message has been sent successfully.", "error": None,"status":status.HTTP_200_OK},
        status=status.HTTP_200_OK
    )

@api_view(["GET", "POST"])
def subscription_list_create(request):
    if request.method == "GET":
        subs = SubscriptionModel.objects.all()
        serializer = SubscriptionSerializer(subs, many=True)
        return Response(serializer.data)
    
    elif request.method == "POST":
        serializer = SubscriptionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET','PATCH'])
def subscription_update(request):
    # Check if the user is an admin
    if not request.user.is_staff:
        return Response(
            {'error': 'You are not authorized to perform this action'},
            status=status.HTTP_403_FORBIDDEN
        )

    if request.method == 'GET':
        subscriptions = SubscriptionModel.objects.all()
        serializer = SubscriptionSerializer(subscriptions, many=True)
        return Response(
            {'message': 'Subscriptions retrieved successfully', 'data': serializer.data},
            status=status.HTTP_200_OK
        )
    
    if request.method == 'PATCH':
        id = request.GET.get('id')
        subscription = SubscriptionModel.objects.get(id=id)
        serializer = SubscriptionSerializer(subscription, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {'message': 'Subscription updated successfully', 'data': serializer.data},
                status=status.HTTP_200_OK
            )
        return Response(
            {'error': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

rapid_key="77b7e60019msh7662daab8721e90p1fe690jsnbf9915fefaaf"

# @api_view(['GET'])
# def fetch_entity_id(request):
#     query = request.GET.get("query", "Dhaka")  # Get query from request params

#     url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchDestination"

#     querystring = {"query": query}

#     headers = {
#         "x-rapidapi-key": "2dd07f23c4mshddd5a83b6650d2dp15f83fjsneac9fea610bf",
#         "x-rapidapi-host": "booking-com15.p.rapidapi.com"
#     }

#     try:
#         response = requests.get(url, headers=headers, params=querystring)
#         response.raise_for_status()
#         return Response(response.json())
#     except requests.exceptions.RequestException as e:
#         return Response({"error": str(e)}, status=500)
    # try:
    #     print("=====================")
    #     print(response)
    #     data = response.json()
    #     mew =(data["data"][0].get("entityId"))
    #     return
    #     if data.get("data") and isinstance(data["data"], list):
    # except Exception as e:
    #     print(f"Error fetching entity ID: {e}")
    # return None



@api_view(['GET'])
def get_hotel_info(request):
    """
    Django view to search hotels by destination and return formatted hotel details for up to 5 hotels,
    sorted by offer price (lowest to highest). Handles missing fields with error messages.
    Expects a 'search' query parameter (e.g., /hotels/?search=Dhaka).
    Returns JSON with hotel details or error message.
    """
    search_name = request.query_params.get('search')
    if not search_name:
        return Response(
            {"error": "Search parameter is required."},
            status=status.HTTP_400_BAD_REQUEST
        )
    headers = {
        # "x-rapidapi-key": "2dd07f23c4mshddd5a83b6650d2dp15f83fjsneac9fea610bf",
        "x-rapidapi-key": rapid_key,
        "x-rapidapi-host": "booking-com15.p.rapidapi.com"
    }

    # Search for destination ID
    url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchDestination"
    querystring = {"query": search_name}
    print(url)
    try:
        response = requests.get(url, headers=headers, params=querystring)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        return Response(
            {"error": f"Failed to fetch destination data: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    # Extract city-level dest_id
    dest_id = None
    if data.get("status") and data.get("data"):
        for result in data["data"]:
            if result.get("search_type") == "city":
                dest_id = result.get("dest_id")
                break
        if not dest_id:
            return Response(
                {"error": "No city-level destination found."},
                status=status.HTTP_404_NOT_FOUND
            )
    else:
        return Response(
            {"error": "Could not fetch destination data."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    # Get hotels using the dest_id
    url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchHotels"
    arrival = date.today()
    departure = arrival + timedelta(days=5)
    querystring = {
        "dest_id": dest_id,
        "search_type": "CITY",
        "arrival_date": arrival.isoformat(),
        "departure_date": departure.isoformat(),
        "currency_code": "USD"
    }
    try:
        response = requests.get(url, headers=headers, params=querystring)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        return Response(
            {"error": f"Failed to fetch hotel data: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    hotels = data.get("data", {}).get("hotels", [])
    if not hotels:
        return Response(
            {"error": "No hotels found for the given destination."},
            status=status.HTTP_404_NOT_FOUND
        )

    # Fetch details for up to 5 hotels
    hotel_details = []
    for hotel in hotels[:1]:  # Limit to 5 hotels
        hotel_id = hotel.get('hotel_id')
        if not hotel_id:
            hotel_details.append({
                "error": "Hotel ID missing in search results."
            })
            continue

        url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/getHotelDetails"
        querystring = {
            "hotel_id": hotel_id,
            "arrival_date": arrival.isoformat(),
            "departure_date": departure.isoformat(),
            "currency_code": "USD"
        }
        try:
            response = requests.get(url, headers=headers, params=querystring)
            response.raise_for_status()
            hotel_data = response.json()
        except requests.RequestException as e:
            hotel_details.append({
                "hotel_id": hotel_id,
                "error": f"Failed to retrieve data: {str(e)}"
            })
            continue

        # Extract and format hotel details
        if hotel_data.get('status') and hotel_data.get('data'):
            data = hotel_data['data']

            # Check for required fields
            required_fields = {
                'hotel_name': data.get('hotel_name'),
                'hotel_id': data.get('hotel_id'),
                'url': data.get('url'),
                'product_price_breakdown': data.get('product_price_breakdown'),
                'facilities_block': data.get('facilities_block'),
                'latitude': data.get('latitude'),
                'longitude': data.get('longitude')
            }
            missing_fields = [key for key, value in required_fields.items() if value is None]

            if missing_fields:
                hotel_details.append({
                    "hotel_id": hotel_id,
                    "error": f"Missing required fields: {', '.join(missing_fields)}"
                })
                continue
            # hotel_info_url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/getDescriptionAndInfo"
            # hotel = {"hotel_id": hotel_id, "languagecode": "en-us"}

            # hotel_info_res = requests.get(hotel_info_url, headers=headers, params=hotel)
            # hotel_info_res.raise_for_status()
            # data = hotel_info_res.json()
            # print(data)

            # Safely access nested fields
            rooms = data.get('rooms', {})
            first_room_key = list(rooms.keys())[0] if rooms else None
            photos = rooms.get(first_room_key, {}).get('photos', [{}]) if first_room_key else [{}]
            hotel_image = photos[0].get('url_original', 'N/A')
            offer_price = data['product_price_breakdown'].get('gross_amount', {}).get('amount_rounded', 'N/A')
            facilities = data['facilities_block'].get('facilities', [])

            hotel_info = {
                "hotel_name": data['hotel_name'],
                "hotel_id": data['hotel_id'],
                "hotel_url": data['url'],
                "hotel_image": hotel_image,
                "offer_price": offer_price,
                "numeric_price": float(data['product_price_breakdown']['gross_amount']['value']) if data['product_price_breakdown'].get('gross_amount', {}).get('value') else float('inf'),
                "dates": data.get('arrival_date', 'N/A'),
                "tags": ", ".join(facility.get('name', 'Unknown') for facility in facilities),
                "coordinates": {
                    "latitude": data['latitude'],
                    "longitude": data['longitude']
                }
            }
            hotel_details.append(hotel_info)
        else:
            hotel_details.append({
                "hotel_id": hotel_id,
                "error": "Failed to retrieve hotel details."
            })

    # Sort hotels by numeric_price (lowest to highest)
    hotel_details = sorted(
        hotel_details,
        key=lambda x: x.get('numeric_price', float('inf'))
    )

    # Remove numeric_price from the response to match the required output format
    for hotel in hotel_details:
        hotel.pop('numeric_price', None)

    return Response({"hotels": hotel_details}, status=status.HTTP_200_OK)