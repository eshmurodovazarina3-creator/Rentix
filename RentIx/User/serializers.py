from rest_framework import serializers
from .models import (
    User, Company, Manager, Image, Car, Order
)

class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ("phone")
        model = User
