from .base import *
import cloudinary
import cloudinary.uploader
import cloudinary.api
from cloudinary.utils import cloudinary_url
# ALLOWED_HOSTS = [
#     "192.168.10.40",
#     "127.0.0.1"
#     "localhost:5173",
#     "localhost:5174",
#     ]
ALLOWED_HOSTS = ["*"]
# 

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'martin_new_db',
        'USER': 'postgres',
        'PASSWORD': 'sr',
        'HOST': 'localhost',
        'PORT': '5432'
    }
}

CORS_ALLOWED_ORIGINS = [
    "http://192.168.10.40",
    "http://localhost:5173",
    "http://localhost:5174",
]

CORS_ALLOW_ALL_ORIGINS = True

cloudinary.config(
    cloud_name="disg8h4vk",
    api_key="186994236983933",
    api_secret="VYHTZezyzCEdNBdRW2qTsazQpwE",
    secure=True
)
DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'