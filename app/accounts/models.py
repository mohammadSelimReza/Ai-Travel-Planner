from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from shortuuid.django_fields import ShortUUIDField

from .managers import CustomUserManager
from cloudinary.models import CloudinaryField

# Create your models here.
class CustomUser(AbstractUser):
    user_id = ShortUUIDField(
        length=8,
        max_length=10,
        alphabet="abcdefghijklmnopqrstuvwxyz0123456789#@-",
        unique=True,
        primary_key=True,
    )
    full_name = models.CharField(max_length=255,null=True)
    username = models.CharField(max_length=150, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True,db_index=True)
    otp = models.CharField(null=True,blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)
    objects = CustomUserManager()
    
    def is_otp_valid(self):
        if not self.otp or not self.otp_created_at:
            return False
        return timezone.now() <= self.otp_created_at + timedelta(minutes=10)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    def save(self, *args, **kwargs):
        if self.full_name and " " in self.full_name:
            try:
                first, last = self.full_name.split(" ", 1)  # Split on first space only
                if not self.first_name:
                    self.first_name = first
                if not self.last_name:
                    self.last_name = last
            except ValueError:
                # Handle single names (e.g., "John")
                if not self.first_name:
                    self.first_name = self.full_name
                if not self.last_name:
                    self.last_name = ""
        super(CustomUser, self).save(*args, **kwargs)
    
    def __str__(self):
        if self.full_name:
            return self.full_name
        else:
            return self.email
        
class Profile(models.Model):
    user = models.OneToOneField(CustomUser,on_delete=models.CASCADE,related_name='profile')
    images = CloudinaryField('image',null=True,blank=True)
    city = models.CharField(null=True,blank=True)
    subs_active = models.BooleanField(default=False)
    trial = models.IntegerField(default=0,null=True)
    
    def __str__(self):
        return f"Profile of {self.user.full_name}"