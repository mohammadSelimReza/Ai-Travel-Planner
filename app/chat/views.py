from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import ChatModel, Message
from .serializers import ChatModelSerializer, MessageSerializer
from .ai_chatbot import TravelChatbot,main
from app.booking.utilities import fetch_hotels_by_destination
from .plan import call_openai_chat
# from .ai_travel_plan import call_openai_chat 
# Dummy AI function — replace this with your real AI agent function
import json
import re
def clean_json_markdown_block(text: str) -> str:
    """
    Removes Markdown-style ```json ... ``` wrappers from OpenAI responses.
    """
    return re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_message(request, id=None):
    user = request.user
    profile = getattr(user, 'profile', None)

    if not profile:
        return Response({"error": "User profile not found."}, status=400)

    if profile.subs_active == "False" and profile.trial >= 3:
        return Response({
            "error": "You have reached the free message limit. Please upgrade your plan to continue.",
            "upgrade_plan":True
        }, status=403)

    text = request.data.get("text")
    language = request.data.get("language", "en")

    if not text:
        return Response({"error": "Message text is required."}, status=400)

    # Create or retrieve the chat session
    if id is None:
        session = ChatModel.objects.create(user=user, session_name=text[:50])
    else:
        session = ChatModel.objects.filter(id=id, user=user).first()
        if not session:
            return Response({"error": "Chat session not found."}, status=404)

    # Get conversation history for context
    history = [
        {"role": role, "content": content}
        for msg in Message.objects.filter(session=session).order_by('timestamp')
        for role, content in [("user", msg.text), ("assistant", msg.response)]
    ]

    # Call AI main logic
    try:
        result = main(text, language, history)
    except Exception as e:
        return Response({"error": f"AI processing failed: {str(e)}"}, status=500)

    response_text = result if isinstance(result, str) else result.get("response", "")
    travel_data = {"status": "incomplete", "travel_info": {}, "missing_info": [], "confirmed": False}
    destination, itinerary, travel_summary = None, None, None

    if isinstance(result, dict) and "details" in result:
        travel_data = result["details"]
        destination = travel_data.get("travel_info", {}).get("to")

        if travel_data.get("status") == "complete":
            try:
                hotels_data = {"hotels": fetch_hotels_by_destination(destination)} if destination else {"hotels": []}
            except Exception as e:
                hotels_data = {"hotels": []}

            try:
                itinerary_response = call_openai_chat(travel_data, hotels_data, language)
                cleaned = clean_json_markdown_block(itinerary_response)
                itinerary = json.loads(cleaned)
            except json.JSONDecodeError as e:
                itinerary = None
                response_text += f"\n\nError parsing AI response: {str(e)}\n\nRaw response: {itinerary_response}"
            except Exception as e:
                itinerary = None
                response_text += f"\n\nError generating itinerary: {str(e)}"

    # Save message
    message = Message.objects.create(
        session=session,
        text=text,
        response=response_text,
        full_response=result if isinstance(result, dict) else None
    )
    message_data = MessageSerializer(message).data

    # Increment trial if not subscribed
    if profile.subs_active == "False":
        profile.trial += 1
        profile.save()

    # Prepare travel summary
    if travel_data.get("status") == "complete":
        info = travel_data.get("travel_info", {})
        travel_summary = {
            "destination": destination,
            "from": info.get("from"),
            "duration": info.get("duration"),
            "travel_dates": info.get("when"),
            "group_size": info.get("traveling_with"),
            "purpose": info.get("purpose"),
            "transportation": info.get("transportation"),
            "confirmed": travel_data.get("confirmed", False),
        }

        session.travel_summary = travel_summary
        session.itinerary = itinerary
        session.save()

    return Response({
        "session_id": session.id,
        "message_id": message.id,
        "messages": [message_data],
        "travel_summary": travel_summary,
        "itinerary": itinerary,
        "status": travel_data.get("status", "incomplete"),
        "upgrade_plan":False
    }, status=200)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def chat_history(request, session_id):
    user = request.user

    if request.method == "GET":
        try:
            session = ChatModel.objects.get(id=session_id, user=user)
        except ChatModel.DoesNotExist:
            return Response({"error": "Chat session not found."}, status=404)

        messages = Message.objects.filter(session=session).order_by('timestamp')[:50]
        serializer = MessageSerializer(messages, many=True)

        return Response({
            "session_id": session.id,
            "messages": serializer.data,
            "travel_summary": session.travel_summary,
            "itinerary": session.itinerary
            
        })
    

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_sessions(request):
    user = request.user
    sessions = ChatModel.objects.filter(user=user)
    serializer = ChatModelSerializer(sessions, many=True)
    return Response(serializer.data)




    
    

