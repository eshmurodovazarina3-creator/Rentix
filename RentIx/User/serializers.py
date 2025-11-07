from rest_framework import serializers
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext_lazy as _
from datetime import timedelta, datetime
from .models import (
    User, Company, CompanyWorkDay, Manager, Image, Car, Order, ValidatedCode, Verification,
    Rate, Chat, ChatMessage, Notification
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
        fields = ('phone', 'code', 'full_name', 'tg_nick', 'telegram_id')


class CompanyWorkDaySerializer(serializers.ModelSerializer):
    class Meta:
        model = CompanyWorkDay
        fields = ["id", "day", "start_time", "end_time", "is_working", "is_24_7"]


class CompanySerializer(serializers.ModelSerializer):
    work_days = CompanyWorkDaySerializer(many=True, read_only=True)

    class Meta:
        model = Company
        fields = ["id", "name", "owner", "created_at", "work_days"]


class OrderPage(serializers.ModelSerializer):
    class Meta:
        fields = ("location_from", "location_to", "start_time", "end_time")
        model = Order


class OderSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ("company", "driver", "manager", "car", "location_from", "location_to", "start_time", "end_time", "cost", "status", "with_driver")
        model = Order


class CarSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ("company", "car_model", "car_name", "car_number", "car_color", "car_image", "tex_pasport", "status_busy", "status_car", "baggage", "Transmission", "conditioner")
        model = Car


class AvailableCarsRequestSerializer(serializers.Serializer):
    """
    Foydalanuvchidan mashinalarni qidirish oralig‘ini so‘raydigan serializer.
    start_time va end_time datetime formatida bo‘lishi kerak.
    Masalan: 2026-10-10T12:00 yoki 2026-10-10 12:00
    """
    start_time = serializers.CharField(required=True)
    end_time = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    hours = serializers.IntegerField(required=False, min_value=1)
    def validate(self, attrs):
        start_str = attrs.get("start_time")
        end_str = attrs.get("end_time")
        hours = attrs.get("hours")
        start_time = parse_datetime(start_str)
        if not start_time:
            raise serializers.ValidationError(
                {"start_time": "Sana va vaqt formati xato. Masalan: 2026-10-10T12:00"}
            )
        if end_str:
            end_time = parse_datetime(end_str)
            if not end_time:
                raise serializers.ValidationError(
                    {"end_time": "Sana va vaqt formati xato. Masalan: 2026-10-12T10:00"}
                )
        elif hours:
            end_time = start_time + timedelta(hours=hours)
        else:
            end_time = start_time + timedelta(hours=24)
        if end_time <= start_time:
            raise serializers.ValidationError(
                {"end_time": "Tugash vaqti boshlanish vaqtidan keyin bo‘lishi kerak."}
            )
        attrs["start_time"] = start_time
        attrs["end_time"] = end_time
        return attrs
    

class CreateAdminSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ("name", "owner")
        model = Company


class ManagerSerializer(serializers.ModelSerializer):
    class Meta:
        fields = "__all__"
        model = Manager


class RateSerializer(serializers.ModelSerializer):
    class Meta:
        fields = "__all__"
        model = Rate


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True)

    class Meta:
        model = ChatMessage
        fields = ['id', 'sender', 'sender_name', 'message', 'created_at']
        read_only_fields = ['id', 'created_at', 'sender_name']


class ChatSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    manager_name = serializers.CharField(source='manager.user.full_name', read_only=True)

    class Meta:
        model = Chat
        fields = ['id', 'user', 'user_name', 'manager', 'manager_name', 'messages', 'created_at']
        read_only_fields = ['id', 'created_at', 'messages']


class NotificationSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    manager_name = serializers.CharField(source='manager.user.full_name', read_only=True)

    class Meta:
        model = Notification
        fields = ['id', 'user', 'user_name', 'manager', 'manager_name',
                  'title', 'message', 'is_read', 'created_at']
        read_only_fields = ['id', 'created_at', 'user_name', 'manager_name']


class UserTokenRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15, required=True)
    telegram_id = serializers.IntegerField(required=True)

    def validate_phone(self, value):
        """
        Telefon raqamini tozalab, faqat raqamlardan iboratligini tekshiradi.
        """
        phone = value.strip().replace(' ', '').replace('+', '')
        if not phone.isdigit():
            raise serializers.ValidationError(_("Telefon raqami faqat raqamlardan iborat bo'lishi kerak."))
        if len(phone) < 9:
            raise serializers.ValidationError(_("Telefon raqami juda qisqa."))
        return phone

    def validate_telegram_id(self, value):
        """
        Telegram ID musbat raqam bo'lishi kerak.
        """
        if value <= 0:
            raise serializers.ValidationError(_("Telegram ID musbat raqam bo'lishi kerak."))
        return value