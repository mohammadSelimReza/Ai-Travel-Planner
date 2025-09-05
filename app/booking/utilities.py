import random

import requests
from datetime import date, timedelta
from django.conf import settings
rapid_key="77b7e60019msh7662daab8721e90p1fe690jsnbf9915fefaaf"

def generate_random_id():
    return random.randint(1234,9999)


def fetch_hotels_by_destination(destination_name: str, max_results=5):
    headers = {
        "x-rapidapi-key": rapid_key,
        "x-rapidapi-host": "booking-com15.p.rapidapi.com"
    }

    # Step 1: Get destination ID
    search_url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchDestination"
    try:
        res = requests.get(search_url, headers=headers, params={"query": destination_name})
        res.raise_for_status()
        results = res.json()
    except Exception as e:
        raise Exception(f"Destination fetch failed: {e}")

    dest_id = None
    for item in results.get("data", []):
        if item.get("search_type") == "city":
            dest_id = item.get("dest_id")
            break
    if not dest_id:
        raise Exception("City-level destination not found.")

    # Step 2: Fetch hotels
    arrival = date.today()
    departure = arrival + timedelta(days=5)
    hotel_url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchHotels"
    hotel_params = {
        "dest_id": dest_id,
        "search_type": "CITY",
        "arrival_date": arrival.isoformat(),
        "departure_date": departure.isoformat(),
        "currency_code": "USD"
    }

    try:
        res = requests.get(hotel_url, headers=headers, params=hotel_params)
        res.raise_for_status()
        hotels = res.json().get("data", {}).get("hotels", [])[:max_results]
    except Exception as e:
        raise Exception(f"Hotel search failed: {e}")

    # Step 3: Fetch hotel details
    hotel_details = []
    for hotel in hotels:
        hotel_id = hotel.get("hotel_id")
        if not hotel_id:
            continue

        detail_url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/getHotelDetails"
        detail_params = {
            "hotel_id": hotel_id,
            "arrival_date": arrival.isoformat(),
            "departure_date": departure.isoformat(),
            "currency_code": "USD"
        }

        try:
            res = requests.get(detail_url, headers=headers, params=detail_params)
            res.raise_for_status()
            data = res.json().get("data")
        except Exception as e:
            continue

        if not data:
            continue

        price = data.get("product_price_breakdown", {}).get("gross_amount", {}).get("value", float("inf"))
        photos = next(iter(data.get("rooms", {}).values()), {}).get("photos", [{}])
        image_url = photos[0].get("url_original", "N/A") if photos else "N/A"
        facilities = ", ".join(f.get("name", "") for f in data.get("facilities_block", {}).get("facilities", []))

        hotel_details.append({
            "hotel_name": data.get("hotel_name"),
            "hotel_url": data.get("url"),
            "hotel_image": image_url,
            "offer_price": data.get("product_price_breakdown", {}).get("gross_amount", {}).get("amount_rounded", "N/A"),
            "tags": facilities,
            "coordinates": {
                "latitude": data.get("latitude"),
                "longitude": data.get("longitude")
            },
            "numeric_price": price
        })

    hotel_details = sorted(hotel_details, key=lambda x: x.get("numeric_price", float("inf")))
    for h in hotel_details:
        h.pop("numeric_price", None)

    return hotel_details