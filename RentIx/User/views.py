from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from random import randint
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
import pytz
from django.conf import settings
from django.utils.translation import gettext_lazy as _

from .models import (
    User, Company, Manager, Image, Car, Order, ValidatedCode, Verification
)
from .serializers import (
    PhoneSerializer, SMSCodeSerializer, Validateser
)

utc = pytz.timezone(settings.TIME_ZONE)
min = 1
def send_sms(phone_number, step_reset=None, change_phone=None):
    try:
        verify_code = randint(1111, 9999)
        try:
            obj = Verification.objects.get(phone=phone_number)
        except Verification.DoesNotExist:
            obj = Verification(phone=phone_number, verify_code=verify_code)
            obj.step_reset=step_reset 
            obj.step_change_phone=change_phone
            obj.save()
            context = {'phone_number': str(obj.phone), 'verify_code': obj.verify_code,
                       'lifetime': _(f"{min} minutes")}
            return context
        time_now = d.datetime.now(utc)
        diff = time_now - obj.created
        three_minute = d.timedelta(minutes=min)
        if diff <= three_minute:
            time_left = str(three_minute - diff)
            return {'message': _(f"Try again in {time_left[3:4]} minute {time_left[5:7]} seconds")}
        obj.delete()
        obj = Verification(phone=phone_number)
        obj.verify_code=verify_code 
        obj.step_reset=step_reset
        obj.step_change_phone=change_phone
        obj.save()
        context = {'phone_number': str(obj.phone), 'verify_code': obj.verify_code, 'lifetime': _(f"{min} minutes")}
        return context
    except Exception as e:
        print(f"\n[ERROR] error in send_sms <<<{e}>>>\n")


class PhoneView(APIView):
    queryset = User.objects.all()
    serializer_class = PhoneSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(request_body=PhoneSerializer, tags = ['Register'])
    def post(self, request, *args, **kwargs):
        phone_number = str(request.data.get("phone"))
        if phone_number.isdigit() and len(phone_number)>8:
            user = User.objects.filter(phone__iexact=phone_number)
            if user.exists():
                return Response({
                    "status": False,
                    "detail": "Bu raqam avval registerdan otgan."
                })
            else:
                code = send_sms(phone_number)
                if 'verify_code' in code:
                    code = str(code['verify_code'])
                    try:
                        validate = ValidatedCode.objects.get(phone=phone_number)
                        if validate.validated:
                            validate.code = code
                            validate.validated= False
                            validate.save()
                        
                    except ValidatedCode.DoesNotExist as e:
                        phon = ValidatedCode.objects.filter(phone__iexact=phone_number)
                        print("expect")
                        if not phon.exists():
                            ValidatedCode.objects.create(phone=phone_number, code=code, validated=False)
                        else:
                            Response({"phone": "mavjud"})

                return Response({
                    "status": True,
                    "detail": "SMS xabarnoma jo'natildi",
                    "code":code 
                })
        else:
            if len(phone_number)<8:
                return Response({"detail":"Telefon raqamingizni kod bilan kiriting!"})
            else:    
                return Response({
                    "status": False,
                    "detail": "Telefon raqamni kiriting ."
                })


    def send_code(phone, code):
        if phone:
            code = randint(999, 9999)
            print(code)
            return code
        else:
            return False


class CodeView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(request_body=SMSCodeSerializer, tags = ['Register'])
    def post(self, request):
        phone_number = request.data.get('phone', True)
        code_send = request.data.get('code', True)
        if not phone_number and code_send:
            return Response({
                    'status': False,
                    'detail': 'codeni va phone ni kiriting'
                })

        try:
            verify = ValidatedCode.objects.get(phone=phone_number, validated=False)
            if verify.code == code_send:
                    verify.count += 1
                    verify.validated = True
                    verify.save()

                    return Response({
                        'status': True,
                        'detail': "code to'g'ri"
                        })
            else:
                return Response({
                   'status': False,
                   'error': "codeni to'g'ri kiriting"})
            
        except ValidatedCode.DoesNotExist as e:
            return Response({
               'error': "code aktiv emas yoki mavjud emas, boshqa code oling"
            })

        


class ValidatedcodeView(APIView):
    @swagger_auto_schema(tags=['User'])
    def post(self, request, *args, **kwargs):
        phone = request.data.get('phone', False)
        code_sent = request.data.get('code', False)

        if phone and code_sent:
            old = ValidatedCode.objects.filter(phone__iexact=phone)
            if old.exists():
                old = old.first()
                code = old.code
                if str(code_sent) == str(code):
                    old.validated = True
                    old.save()   
                    return Response({
                        'status': True,
                        'detail': "code to'g'ri"
                        })
                else:
                    return Response({
                        'status': False,
                        'detail': "code noto'g'ri"
                        })
            else:
                return Response({
                    'status': False,
                    'detail': "code aktiv emas yoki mavjud emas, boshqa code oling"
                    })