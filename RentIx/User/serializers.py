from rest_framework import serializers
from .models import (
    User, Company, Manager, Image, Car, Order, ValidatedCode, Verification
)

class PhoneSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=255)

    def validate_phone(self, value):
        if not value.startswith('+998'):
            raise serializers.ValidationError("Phone number must start with +998")
        return value
    
    
class SMSCodeSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=255)
    code = serializers.CharField(max_length=255)

    def validate_phone(self, value):
        if not value.startswith('+998'):
            raise serializers.ValidationError("Phone number must start with +998")
        return value
    
class Validateser(serializers.ModelSerializer):

    class Meta:
        model = ValidatedCode
        fields = ('phone', 'code')


class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('phone', 'code', 'full_name', 'tg_nick')