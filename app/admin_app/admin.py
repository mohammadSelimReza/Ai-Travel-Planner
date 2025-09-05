from django.contrib import admin
from .models import PakageModel,PakageModelPlan,BookCustomPlan
# Register your models here.

admin.site.register(PakageModel)
admin.site.register(PakageModelPlan)
admin.site.register(BookCustomPlan)
