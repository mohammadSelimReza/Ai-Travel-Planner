from django.db import models
from shortuuid.django_fields import ShortUUIDField
from cloudinary.models import CloudinaryField
from app.accounts.models import CustomUser
# Create your models here.
class PakageModel(models.Model):
    id = ShortUUIDField(
        length=16,
        max_length=40,
        alphabet="abcdefg1234",
        primary_key=True,
    )
    image = CloudinaryField(null=True,blank=True)
    title = models.CharField(max_length=100)
    info = models.TextField()
    price = models.IntegerField()
    
    def __str__(self):
        return self.title

class PakageModelPlan(models.Model):
    pakage_id = models.ForeignKey(PakageModel, on_delete=models.CASCADE,related_name='plans')
    day_no = models.CharField(max_length=50)
    plan_info = models.TextField()
    
    def __str__(self):
        return f"{self.pakage_id} - {self.day_no}"
    
class BookCustomPlan(models.Model):
    order_id = ShortUUIDField(
        length=4,
        max_length=6,
        alphabet="abcdefg1234",
        primary_key=True,
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE,related_name='book_plan')
    pakage = models.ForeignKey(PakageModel, on_delete=models.CASCADE,related_name='book_plan')
    is_paid = models.BooleanField(default=False)
    pending = models.BooleanField(default=True)
    order_created = models.DateTimeField(auto_now_add=True)
    
    
    def __str__(self):
        return f"{self.user} - {self.pakage}"
    
    
class TermsaAndPolicy(models.Model):
    terms_and_conditions = models.TextField()
    privacy_policy = models.TextField()
    
    def __str__(self):
        return "Terms and Policy"
    