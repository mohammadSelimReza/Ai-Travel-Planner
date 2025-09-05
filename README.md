# AI Travel Planner — Intelligent Trip Assistant

Welcome to **AI Travel Planner**, an AI-integrated platform designed to make trip planning smarter and more personal.  
Users can **sign up / log in**, chat with an AI assistant to plan their next trip, and create a **memory journal** to store experiences.

The system also scrapes travel data from **Booking.com** and other platforms to provide tailored recommendations based on user preferences.

---

## Features

- 💬 **AI Chat for Trip Planning**  
  Plan your journey by chatting with an AI travel assistant.

- 📝 **Travel Memory Journal**  
  Create and store journals of past and upcoming trips.

- 🔐 **User Authentication**  
  Secure login and signup with JWT, social authentication, and session management.

- 🌍 **Smart Data Integration**  
  Scrape and fetch travel data from Booking.com and other sources.

- 💳 **Payment Integration**  
  Stripe support for premium features or bookings.

- 🖼️ **Media Storage**  
  Upload and manage images via Cloudinary.

---

## Technology Stack

- **Frameworks & Auth:** Django 5.x, Django REST Framework, dj-rest-auth, Django Allauth
- **AI Integration:** OpenAI API
- **Database:** PostgreSQL
- **Scraping & Async:** aiohttp, Booking.com scraping integration, requests
- **Media & Storage:** Pillow, Cloudinary, django-cloudinary-storage
- **Security & Auth:** Simple JWT, OAuthlib
- **Documentation:** drf-yasg (Swagger/OpenAPI)
- **Payments:** Stripe
- **Utilities:** python-dotenv, tqdm, rich

---

## Getting Started

### Prerequisites

- Python 3.11+
- pip
- Virtualenv (recommended)
- PostgreSQL or another database

### Installation

1. Clone the repository

   ```bash
   git clone <clone url>
   cd <dir>
   ```

2. Create and activate a virtual environment

   ```bash
   python -m venv env
   source env/bin/activate  # On Windows: env\Scripts\activate
   ```

3. Install dependencies

   ```bash
   pip install -r requirements.txt
   ```

4. Configure your database settings in settings.py or via environment variables.
5. Apply migrations:

   ```bash
   python manage.py migrate

   ```

6. Run the development server

   ```bash
   python manage.py runserver
   ```

# API Documentation

Swagger/OpenAPI documentation is available at:

    http://127.0.0.1:8000/

# Contribution

Contributions and suggestions are welcome! Please fork the repository and open a pull request with your proposed changes.

# Contact

For questions or feedback, please reach out at [selim.reza.uits@gmail.com].

# AmericatoBD — Automating Global Shopping, Simplified
