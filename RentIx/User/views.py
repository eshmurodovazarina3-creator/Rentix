import requests
from django.shortcuts import redirect
from django.apps import AppConfig
from rest_framework import viewsets, permissions
from rest_framework.views import APIView
from rest_framework import status
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from random import randint
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
import pytz
from .utils import is_within_work_hours
from django.utils import timezone
import datetime as d
from django.conf import settings
from django.core.exceptions import ValidationError
from rest_framework_simplejwt.authentication import JWTAuthentication
from datetime import timedelta
from django.utils.dateparse import parse_datetime
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from django.utils.translation import gettext_lazy as _

from .models import (
    User, Company, Manager, Image, Car, Order, ValidatedCode, Verification, Rate,
    ChatMessage, Chat, Notification, CompanyWorkDay
)
from .serializers import (
    PhoneSerializer, SMSCodeSerializer, Validateser, RegisterSerializer, OrderPage, OderSerializer,
    CarSerializer, AvailableCarsRequestSerializer, CreateAdminSerializer, ManagerSerializer,
    RateSerializer, ChatMessageSerializer, ChatSerializer, NotificationSerializer,
    OderSerializer, CompanyWorkDaySerializer, UserTokenRequestSerializer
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
    @swagger_auto_schema(tags=['Register'])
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
            

class RegisterView(APIView):
    serializer_class = RegisterSerializer

    @swagger_auto_schema(tags=['Register'], request_body=RegisterSerializer)
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        phone = serializer.validated_data.get('phone')
        code = serializer.validated_data.get('code')
        full_name = serializer.validated_data.get('full_name')
        tg_nick = serializer.validated_data.get('tg_nick')
        telegram_id = serializer.validated_data.get('telegram_id')

        # ✅ Telefon raqamni normalize qilamiz (bo‘shliq, + belgini olib tashlaymiz)
        phone = str(phone).strip().replace(' ', '').replace('+', '')

        # ✅ Telegram nick tekshiruvi
        if tg_nick and not tg_nick.startswith('@'):
            return Response({
                "status": False,
                "detail": _("Telegram nick '@' bilan boshlanishi kerak.")
            }, status=status.HTTP_400_BAD_REQUEST)

        # ✅ Telefon raqami SMS orqali tasdiqlanganmi?
        verify = ValidatedCode.objects.filter(phone__iexact=phone, validated=True)
        print("✅ ValidatedCode check:", verify)
        if not verify.exists():
            return Response({
                "status": False,
                "detail": _("Telefon raqami SMS orqali tasdiqlanmagan.")
            }, status=status.HTTP_400_BAD_REQUEST)

        # ✅ Agar foydalanuvchi allaqachon mavjud bo‘lsa
        if User.objects.filter(phone=phone).exists():
            return Response({
                "status": False,
                "detail": _("Bu telefon raqam avval ro'yhatdan o'tgan.")
            }, status=status.HTTP_400_BAD_REQUEST)

        # ✅ Foydalanuvchini yaratamiz
        try:
            user_obj = User.objects.create_user(
                phone=phone,
                full_name=full_name,
                tg_nick=tg_nick,
                code=code,
                telegram_id = telegram_id,
                is_phone_verified=True
            )

            # ✅ JWT tokenlar yaratamiz
            access_token = AccessToken.for_user(user_obj)
            refresh_token = RefreshToken.for_user(user_obj)

            return Response({
                "status": True,
                "message": _("Muvafaqqiyatli ro'yhatdan o'tdingiz."),
                "user": {
                    "phone": user_obj.phone,
                    "full_name": user_obj.full_name,
                    "tg_nick": user_obj.tg_nick,
                },
                "access": str(access_token),
                "refresh": str(refresh_token),
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            print(f"❌ Register error: {e}")
            return Response({
                "status": False,
                "detail": _("So'rovingizni bajarishda xatolik yuz berdi."),
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UserProfilView(APIView):
    @swagger_auto_schema(tags = ["User"])
    def get(self, request, pk, *args, **kwargs):
        user = User.objects.filter(id = pk)
        if user.exists():
            serializer = RegisterSerializer(user)
            return Response({
                "user":serializer.data,
                "status":status.HTTP_200_OK
            })
        else:
            return Response({
                "Message":"Bunday user topilmadi",  
                "status":status.HTTP_404_NOT_FOUND
            })

    @swagger_auto_schema(request_body=RegisterSerializer, tags = ["User"])
    def delete(self, request, pk, *args, **kwargs):
        user = User.objects.filter(id = pk)
        if user.exists():
            user.delete()
            return Response({
                "Message":"User muvafaqiyatli o'chirildi",
                "status":status.HTTP_200_OK
            })
        else:
            return Response({
                "Message":"Bunday user topilmadi",
                "status":status.HTTP_404_NOT_FOUND
            })

    @swagger_auto_schema(request_body=RegisterSerializer, tags = ["User"])     
    def patch(self, request, pk, *args, **kwargs):
        user = User.objects.filter(id = pk)
        if user.exists():
            serializer = RegisterSerializer(instanse = user, data = request.data, partial = True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "Message":"User muvafaqiyatli o'zgartirildi",
                    "data":serializer.data,
                    "status":status.HTTP_200_OK
                })
            else:
                return Response({
                    "Message":"Bizga topshirgan ma'lumotlaringiz yetarli emas",
                    "error":serializer.errors,
                    "status":status.HTTP_408_REQUEST_TIMEOUT
                })
        else:
            return Response({
                "Message":"Bunday user topilmadi",
                "status":status.HTTP_404_NOT_FOUND
            })


class OrderPageView(APIView):
    @swagger_auto_schema(request_body=OrderPage, tags = ["Order"])
    def post(self, request, *args, **kwargs):
        serializer = OrderPage(data = request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "Message":"Buyurtma muvafaqiyatli yaratildi",
                "data": serializer.data,
                "status": status.HTTP_200_OK
            })
        else:
            return Response({
                "Message":"Bizga topshirgan ma'lumotlaringiz yetarli emas",
                "error": serializer.errors,
                "status": status.HTTP_408_REQUEST_TIMEOUT
            })


class OrderCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(request_body=OderSerializer, tags=["Order"])
    def post(self, request):
        serializer = OderSerializer(data=request.data)
        if serializer.is_valid():
            company = serializer.validated_data["company"]
            start_time = serializer.validated_data["start_time"]
            end_time = serializer.validated_data["end_time"]
            if not is_within_work_hours(company, start_time, end_time):
                return Response({
                    "detail": "Bu vaqt kompaniya ish soatlariga to‘g‘ri kelmaydi."
                }, status=status.HTTP_400_BAD_REQUEST)
            serializer.save()
            return Response({
                "message": "Buyurtma muvaffaqiyatli yaratildi.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class GetOwnAllOrderView(APIView):
    permission_class = [IsAuthenticated]
    
    @swagger_auto_schema(tags = ["Order"])
    def get_all(self, request, *args, **kwargs):
        order = Order.objects.filter(user = request.user)
        serializer = OderSerializer(order, many = True)
        return Response({
            "orders":serializer.data,   
            "status":status.HTTP_200_OK
        })
        

class OrderChangeView(APIView):
    permission_class = [IsAuthenticated]

    @swagger_auto_schema(request_body = OderSerializer, tags = ["Order"])
    def patch(self, request, pk, *args, **kwargs):
        order = Order.objects.filter(id = pk)
        if order.exists():
            serializer = OderSerializer(instanse = order, data = request.data, partial = True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "order":serializer.data,
                    "status":status.HTTP_200_OK,
                    'messege':"Order muvafaqiyatli o'zgrtirildi"
                })
            else:
                return Response ({
                    'error':serializer.errors,
                    "message":"Bizga topshirgan ma'lumotlaringiz yetarli emas",
                    'status':status.HTTP_200_OK
                })
        else:
            return Response({
                    'messege':"Bunday buyurtma topilmadi",
                    'status':status.HTTP_200_OK
            })
        
    @swagger_auto_schema(request_body = OderSerializer, tags = ["Order"])
    def delete(self, request, pk, *args, **kwargs):
        order = Order.objects.filter(id = pk)
        if order.exists():
            order.delete()
            return Response({
                "Message":"Buyurtma o'chirildi",
                "status":status.HTTP_200_OK
            })
        else:
            return Response({
                "Message":"Bunday buyurtma topilmadi",
                "status":status.HTTP_404_NOT_FOUND
            })
        
    @swagger_auto_schema(tags = ["Order"])
    def get(self, request, pk, *args, **kwargs):
        order = Order.objects.filter(id = pk)
        if order.exists():
            serializer = OderSerializer(order)
            return Response({
                "order":serializer.data,
                "status":status.HTTP_200_OK
            })
        else:
            return Response({
                "Message":"Bunday buyurtma topilmadi",
                "status":status.HTTP_404_NOT_FOUND
            })


class CarCreateView(APIView):
    permission_class = [IsAuthenticated]

    @swagger_auto_schema(request_body = CarSerializer, tags = ["Car"])
    def post(self, request, *args, **kwargs):
        user = request.user
        if user.role == "admin" or user.role == "manager":
            serializer = CarSerializer(data = request.data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "Message":"Mashina muvafaqiyatli ravishda qo'shildi",
                    "data":serializer.data,
                    "status":status.HTTP_200_OK
                })
            else:
                return Response ({
                    'error':serializer.errors,
                    "message":"Bizga topshirgan ma'lumotlaringiz yetarli emas",
                    'status':status.HTTP_400_BAD_REQUEST
                })
        else:
            return Response ({
                    "message":"Sizda bunday ruxsat yo'q",
                    'status':status.HTTP_400_BAD_REQUEST
                })


class GetAllCarView(APIView):
    @swagger_auto_schema(tags = ["Car"])
    def get_all(self, request, *args, **kwargs):
        car = Car.objects.all()
        serializer = CarSerializer(car, many = True)
        return Response({
            "cars":serializer.data,
            "status":status.HTTP_200_OK
        })


class CarCRUDView(APIView):
    permission_class = [IsAuthenticated]

    @swagger_auto_schema(tags = ["Car"])
    def get(self, request, pk, *args, **kwargs):
        user = request.user
        if user.role == "admin" or user.role == "manager":
            car = Car.objects.filter(id = pk)
            if car.exists():
                serializer = CarSerializer(car)
                return Response({
                    "car":serializer.data,
                    "status":status.HTTP_200_OK
                })
            else:
                return Response({
                    "Message":"Bunday mashina topilmadi",
                    "status":status.HTTP_404_NOT_FOUND
                })
        else:
            return Response({
                "Message":"Sizda bunday ruxsat yo'q",
                "status":status.HTTP_400_BAD_REQUEST
            })
        
    @swagger_auto_schema(request_body = CarSerializer, tags = ["Car"])
    def patch(self, request, pk, *args, **kwargs):
        user = request.user
        if user.role == "admin" or user.role == "manager":
            car = Car.objects.filter(id = pk)
            if car.exists():
                serializer = CarSerializer(instanse = car, data = request.data, partial = True)
                if serializer.is_valid():
                    serializer.save()
                    return Response({
                        "Message":"Mashina muvafaqiyatli o'zgartirildi",
                        "data":serializer.data,
                        "status":status.HTTP_200_OK
                    })
                else:
                    return Response({
                        "Message":"Bizga topshirgan ma'lumotlaringiz yetarli emas",
                        "error":serializer.errors,
                        "status":status.HTTP_400_BAD_REQUEST
                    })
            else:
                return Response({
                    "Message":"Bunday mashina topilmadi",
                    "status":status.HTTP_404_NOT_FOUND
                })
        else:
            return Response({
                "Message":"Sizda bunday ruxsat yo'q",
                "status":status.HTTP_400_BAD_REQUEST
            })
        
    @swagger_auto_schema(request_body = CarSerializer, tags = ["Car"])
    def delete(self, request, pk, *args, **kwargs):
        user = request.user
        if user.role == "admin" or user.role == "manager":
            car = Car.objects.filter(id = pk)
            if car.exists():
                car.delete()
                return Response({
                    "Message":"Mashina muvafaqiyatli o'chirildi",
                    "status":status.HTTP_200_OK
                })
            else:
                return Response({
                    "Message":"Bunday mashina topilmadi",
                        "status":status.HTTP_404_NOT_FOUND
                    })
        else:
            return Response({
                "Message":"Sizda bunday ruxsat yo'q",
                "status":status.HTTP_400_BAD_REQUEST
            })
        

def get_available_cars(start_time, end_time):
    """
    Berilgan start_time va end_time oralig‘ida band bo‘lmagan mashinalarni qaytaradi.
    Ikkalasi ham datetime obyektlari bo‘lishi kerak.
    """
    busy_cars = Car.objects.filter(
        orders__start_time__lte=end_time,
        orders__end_time__gte=start_time,
    ).distinct()
    available_cars = Car.objects.exclude(id__in=busy_cars.values_list("id", flat=True))
    return available_cars

class AvailableCarsView(APIView):
    """
    POST /api/available-cars/
    Body:
    {
        "start_time": "2026-10-10T12:00",
        "end_time": "2026-10-15T10:00"
    }
    yoki
    {
        "start_time": "2026-10-10T12:00",
        "hours": 48
    }
    """
    @swagger_auto_schema(request_body = AvailableCarsRequestSerializer, tags = ["Car"])
    def post(self, request):
        serializer = AvailableCarsRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        start_time = serializer.validated_data["start_time"]
        end_time = serializer.validated_data["end_time"]
        cars = get_available_cars(start_time, end_time)
        if not cars.exists():
            return Response(
                {
                    "detail": "Bunday vaqt oralig‘ida mashinamiz yo‘q, uzr."
                },
                status=status.HTTP_404_NOT_FOUND
            )
        car_serializer = CarSerializer(cars, many=True)
        return Response(car_serializer.data, status=status.HTTP_200_OK)


class CreateAdminView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(tags=["Company (Admin CRUD)"])
    def get(self, request, pk=None):
        user = request.user
        if user.role != "superadmin":
            return Response({"detail": "Sizga bunday ruxsat yo‘q."}, status=403)

        if pk:
            company = Company.objects.filter(id=pk).first()
            if not company:
                return Response({"detail": "Bunday kompaniya mavjud emas."}, status=404)
            serializer = CreateAdminSerializer(company)
        else:
            companies = Company.objects.all()
            serializer = CreateAdminSerializer(companies, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(request_body=CreateAdminSerializer, tags=["Company (Admin CRUD)"])
    def post(self, request):
        user = request.user
        if user.role != "superadmin":
            return Response({"detail": "Sizga bunday ruxsat yo‘q."}, status=403)

        serializer = CreateAdminSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

    @swagger_auto_schema(request_body=CreateAdminSerializer, tags=["Company (Admin CRUD)"])
    def patch(self, request, pk):
        user = request.user
        if user.role != "superadmin":
            return Response({"detail": "Sizga bunday ruxsat yo‘q."}, status=403)

        company = Company.objects.filter(id=pk).first()
        if not company:
            return Response({"detail": "Bunday kompaniya mavjud emas."}, status=404)

        serializer = CreateAdminSerializer(company, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)

    @swagger_auto_schema(tags=["Company (Admin CRUD)"])
    def delete(self, request, pk):
        user = request.user
        if user.role != "superadmin":
            return Response({"detail": "Sizga bunday ruxsat yo‘q."}, status=403)

        company = Company.objects.filter(id=pk).first()
        if not company:
            return Response({"detail": "Bunday kompaniya mavjud emas."}, status=404)

        company.delete()
        return Response({"detail": "Kompaniya o‘chirildi."}, status=200)


class CompanyWorkDayCRUDView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(tags=["WorkDay"])
    def get(self, request, company_id=None, pk=None):
        user = request.user

        # Superadmin -> hamma kompaniyalar, Admin -> faqat o‘ziniki
        if user.role == "superadmin":
            if pk:
                obj = CompanyWorkDay.objects.filter(id=pk).first()
                if not obj:
                    return Response({"detail": "Topilmadi"}, status=404)
                serializer = CompanyWorkDaySerializer(obj)
            elif company_id:
                days = CompanyWorkDay.objects.filter(company_id=company_id)
                serializer = CompanyWorkDaySerializer(days, many=True)
            else:
                days = CompanyWorkDay.objects.all()
                serializer = CompanyWorkDaySerializer(days, many=True)
        elif user.role == "admin":
            company = Company.objects.filter(owner=user).first()
            if not company:
                return Response({"detail": "Sizda kompaniya yo‘q."}, status=403)
            days = CompanyWorkDay.objects.filter(company=company)
            serializer = CompanyWorkDaySerializer(days, many=True)
        else:
            return Response({"detail": "Ruxsat yo‘q."}, status=403)

        return Response(serializer.data)

    @swagger_auto_schema(request_body=CompanyWorkDaySerializer, tags=["WorkDay"])
    def post(self, request, company_id=None):
        user = request.user
        if user.role not in ["admin", "superadmin"]:
            return Response({"detail": "Ruxsat yo‘q."}, status=403)

        # faqat superadmin yoki o‘z kompaniyasining admini yaratishi mumkin
        company = None
        if user.role == "admin":
            company = Company.objects.filter(owner=user).first()
        elif user.role == "superadmin":
            company = Company.objects.filter(id=company_id).first()

        if not company:
            return Response({"detail": "Kompaniya topilmadi."}, status=404)

        serializer = CompanyWorkDaySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(company=company)
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

    @swagger_auto_schema(request_body=CompanyWorkDaySerializer, tags=["WorkDay"])
    def patch(self, request, pk):
        user = request.user
        workday = CompanyWorkDay.objects.filter(id=pk).first()
        if not workday:
            return Response({"detail": "Topilmadi."}, status=404)

        # faqat o‘z kompaniyasi bo‘lsa yoki superadmin bo‘lsa
        if user.role != "superadmin" and workday.company.owner != user:
            return Response({"detail": "Ruxsat yo‘q."}, status=403)

        serializer = CompanyWorkDaySerializer(workday, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)

    @swagger_auto_schema(tags=["WorkDay"])
    def delete(self, request, pk):
        user = request.user
        workday = CompanyWorkDay.objects.filter(id=pk).first()
        if not workday:
            return Response({"detail": "Topilmadi."}, status=404)

        if user.role != "superadmin" and workday.company.owner != user:
            return Response({"detail": "Ruxsat yo‘q."}, status=403)

        workday.delete()
        return Response({"detail": "O‘chirildi."}, status=200)


# manager yaratish ko'rilishi kk va rate ing sistem qo'shilishi kk sharhlar ham

class CreateManagerView(APIView):
    permission_class = [IsAuthenticated]

    @swagger_auto_schema(request_body=ManagerSerializer, tags = ["Manager"])
    def post(self, request, *args, **kwargs):
        user = request.user
        if user.role.lower() in ["superadmin" , "admin"]:
            serializer = ManagerSerializer(data = request.data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "Message":"Manager muvaffaqiyatli yaratildi",
                    "data":serializer.data,
                    "status":status.HTTP_200_OK
                })
            else:
                    return Response ({
                    'error':serializer.errors,
                    "message":"Bizga topshirgan ma'lumotlaringiz yetarli emas",
                    'status':status.HTTP_400_BAD_REQUEST
                })
        else:
            return Response({
                "Message":"Sizga bunday ruxsat yo'q",
                "status":status.HTTP_400_BAD_REQUEST
            })
        

class ManagerCRUDView(APIView):
    permission_class = [IsAuthenticated]

    @swagger_auto_schema(tags = ["Manager"])
    def get(self, request, pk, *args, **kwargs):
        user = request.user
        if user.role.lower() in ["superadmin" , "admin"]:
            manager = Manager.objects.filter(id = pk)
            if manager.exists():
                serializer = ManagerSerializer(manager)
                return Response({
                    "Manager":serializer.data,
                    "status":status.HTTP_200_OK
                })
            else:
                return Response({
                    "Message":"Bunday Manager mavjud emas",
                    "status":status.HTTP_200_OK
                })
        else:
            return Response({
                "Message":"Sizga bunday ruxsat yo'q",
                "status":status.HTTP_400_BAD_REQUEST
            })

    @swagger_auto_schema(request_body=ManagerSerializer, tags = ["Manager"])  
    def delete(self, request, pk, *args, **kwargs):
        user = request.user
        if user.role.lower() in ["superadmin" , "admin"]:
            manager = Manager.objects.filter(id = pk)
            if manager.exists():
                manager.delete()
                return Response({
                    "Message":"Manager muvafaqiyatli o'chirildi",
                    "status":status.HTTP_200_OK
                })
            else:
                return Response({
                    "Message":"Bunday Manager mavjud emas",
                    "status":status.HTTP_200_OK
                })
        else:
            return Response({
                "Message":"Sizga bunday ruxsat yo'q",
                "status":status.HTTP_400_BAD_REQUEST
            })
        
    @swagger_auto_schema(request_body=ManagerSerializer, tags = ["Manager"]) 
    def patch(self, request, pk, *args, **kwars):
        user = request.user
        if user.role.lower() in ["superadmin" , "admin"]:
            manager = Manager.objects.filter(id = pk)
            if manager.exists():
                serializer = ManagerSerializer(instanse = manager, data = request.data, partial = True)
                if serializer.is_valid():
                    serializer.save()
                    return Response({
                        "Message":"Manager muvafaqiyatli o'zgartirildi",
                        "status":status.HTTP_200_OK
                    })
                else:
                    return Response ({
                    'error':serializer.errors,
                    "message":"Bizga topshirgan ma'lumotlaringiz yetarli emas",
                    'status':status.HTTP_400_BAD_REQUEST
                })
            else:
                return Response({
                    "Message":"Bunday Manager mavjud emas",
                    "status":status.HTTP_200_OK
                })
        else:
            return Response({
                "Message":"Sizga bunday ruxsat yo'q",
                "status":status.HTTP_400_BAD_REQUEST
            })

#Order + Car ga get kk yana get_all kkmi?

class GoogleRegisterView(APIView):
    """
    Step 1: Google OAuth boshlash
    URL: /api/auth/google/start/
    """
    def get(self, request):
        google_auth_url = (
            "https://accounts.google.com/o/oauth2/v2/auth?"
            f"client_id={settings.GOOGLE_CLIENT_ID}&"
            f"redirect_uri={settings.GOOGLE_REDIRECT_URI}&"
            "response_type=code&"
            "scope=email profile"
        )
        return redirect(google_auth_url)


class GoogleCallbackView(APIView):
    """
    Step 2: Google callback — foydalanuvchini ro‘yxatdan o‘tkazadi va JWT qaytaradi
    URL: /api/auth/google/callback/
    """

    def get(self, request):
        code = request.GET.get("code")
        if not code:
            return Response({"error": "Google code not provided"}, status=status.HTTP_400_BAD_REQUEST)

        # --- Access Token olish ---
        token_url = "https://oauth2.googleapis.com/token"
        token_data = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }
        token_response = requests.post(token_url, data=token_data)
        token_json = token_response.json()
        access_token = token_json.get("access_token")

        if not access_token:
            return Response({"error": "Failed to retrieve Google access token"}, status=400)

        # --- Google user ma'lumotlarini olish ---
        user_info = requests.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"}
        ).json()

        email = user_info.get("email")
        full_name = user_info.get("name")
        google_id = user_info.get("id")
        picture = user_info.get("picture")

        if not email:
            return Response({"error": "Email not provided by Google"}, status=400)

        # --- Foydalanuvchini topish yoki yaratish ---
        username = f"google_{google_id}"
        dummy_phone = f"+999{google_id[-9:]}"  # Google ID asosida "fake" telefon raqam
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "full_name": full_name,
                "phone": dummy_phone,
                "is_phone_verified": True,
            }
        )

        # --- JWT token yaratish ---
        refresh = RefreshToken.for_user(user)
        tokens = {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }

        # --- Javob qaytarish ---
        return Response({
            "message": "User registered via Google" if created else "User logged in via Google",
            "user": {
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "email": email,
                "picture": picture,
            },
            "tokens": tokens
        }, status=status.HTTP_200_OK)
    

class CreateRateView(APIView):
    permission_class = [IsAuthenticated]

    @swagger_auto_schema(request_body=RateSerializer, tags = ['Rate'])
    def post(self, request, *args, **kwargs):
        user = request.user
        serializer = RateSerializer(data = request.data, user = user)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "Message":"Komentariyangiz uchun raxmat",
                "data":serializer.data,
                "status":status.HTTP_201_CREATED
            })
        else:
            return Response({
                "Message":"Bergan ma'lumotlaringiz yetarli emas",
                "status":status.HTTP_203_NON_AUTHORITATIVE_INFORMATION
            })
        
    @swagger_auto_schema(tags = "Rate")
    def get_all(self, request, *args, **kwargs):
        user = request.user
        comments = Rate.objects.filter(user = user)
        if comments.is_exists():
            serializer = RateSerializer(comments, many = True)
            return Response({
                "Message":"Sizning qoldizgan sharhlaring",
                "data":serializer.data,
                "status":status.HTTP_200_OK
            })
        else:
            return Response({
                "Message":"Hozircha siz sharh yaratmagansiz",
                "status":status.HTTP_200_OK
            })
        

class ChatViewSet(viewsets.ModelViewSet):
    """
    ViewSet for user chats. 
    Admins can see all chats, regular users only see their own.
    """
    serializer_class = ChatSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if getattr(self, 'swagger_fake_view', False) or not user.is_authenticated:
            return Chat.objects.none()

        if user.is_staff or user.is_superuser:
            return Chat.objects.all()
        return Chat.objects.filter(user=user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ChatMessageViewSet(viewsets.ModelViewSet):
    """
    ViewSet for chat messages.
    Admins can see all messages, users see only their own chats.
    """
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if getattr(self, 'swagger_fake_view', False) or not user.is_authenticated:
            return ChatMessage.objects.none()

        if user.is_staff or user.is_superuser:
            return ChatMessage.objects.all()

        return ChatMessage.objects.filter(sender=user) | ChatMessage.objects.filter(chat__user=user)

    def perform_create(self, serializer):
        user = self.request.user
        chat = serializer.validated_data['chat']

        if not user.is_staff and chat.user != user:
            raise PermissionError("Siz bu chatga yozish huquqiga ega emassiz.")

        serializer.save(sender=user)


class NotificationViewSet(viewsets.ModelViewSet):
    """
    API for listing, creating, and marking notifications as read.
    Admins see all, users see their own.
    """
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if getattr(self, 'swagger_fake_view', False) or not user.is_authenticated:
            return Notification.objects.none()

        if user.is_staff or user.is_superuser:
            return Notification.objects.all().order_by('-created_at')
        return Notification.objects.filter(user=user).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save()

    def mark_as_read(self, request, pk=None):
        notif = get_object_or_404(Notification, pk=pk, user=request.user)
        notif.is_read = True
        notif.save(update_fields=['is_read'])
        return Response({'status': 'notification marked as read'}, status=status.HTTP_200_OK)
    

class GetUserTokenView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(request_body = UserTokenRequestSerializer, tags=['Register'])
    def post(self, request, *args, **kwargs):
        phone = request.data.get("phone")
        telegram_id = request.data.get("telegram_id")

        if not phone or not telegram_id:
            return Response({
                "status": False,
                "detail": _("phone va telegram_id majburiy!")
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.filter(phone=phone, telegram_id=telegram_id).first()
            print(user)
            print(phone, telegram_id)
            if not user:
                return Response({
                    "status": False,
                    "detail": _("Bunday foydalanuvchi topilmadi.")
                }, status=status.HTTP_404_NOT_FOUND)
            access_token = AccessToken.for_user(user)
            refresh_token = RefreshToken.for_user(user)
            return Response({
                "status": True,
                "message": _("Foydalanuvchi topildi."),
                "user": {
                    "id": user.id,
                    "phone": user.phone,
                    "role": user.role,
                    "full_name": user.full_name,
                    "telegram_id": user.telegram_id,
                },
                "tokens": {
                    "access": str(access_token),
                    "refresh": str(refresh_token),
                }
            }, status=status.HTTP_200_OK)
        except Exception as e:
            print(f"❌ GetUserTokenView error: {e}")
            return Response({
                "status": False,
                "detail": _("So'rovni bajarishda xatolik yuz berdi."),
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)