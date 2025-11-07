from django.contrib import admin
from .models import (
    Notification, ChatMessage, Chat, Rate, Order, Car, Image,
    Manager, Verification, ValidatedCode, User, CompanyWorkDay, Company
)

# Register your models here.
admin.site.register(Notification)
admin.site.register(ChatMessage)
admin.site.register(Chat)
admin.site.register(Rate)
admin.site.register(Order)
admin.site.register(Car)
admin.site.register(Image)
admin.site.register(Manager)
admin.site.register(Verification)
admin.site.register(ValidatedCode)
# admin.site.register(User)
admin.site.register(CompanyWorkDay)
admin.site.register(Company)