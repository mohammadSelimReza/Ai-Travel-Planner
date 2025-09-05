from django.db.models.signals import post_save

from .models import CustomUser, Profile
from app.booking.models import UserSubscriptionModel

def create_user_profile(sender,instance,created,**kwargs):
    if created:
        Profile.objects.create(user=instance)
        UserSubscriptionModel.objects.create(user=instance, package_type=UserSubscriptionModel.PackageType.FREE)
    # if profile needs to updated at the same time user fields update 
    # else:
    #     profile = instance.profile
    #     if profile.full_name != instance.full_name:
    #         profile.full_name = instance.full_name
    #         profile.save()
    
def save_user_profile(sender,instance,created,**kwargs):
    instance.profile.save()
    

post_save.connect(create_user_profile,sender=CustomUser)
post_save.connect(save_user_profile,sender=CustomUser)