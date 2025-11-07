from ast import mod
from django.db import models
from django.conf import settings                                                                                                                        
from django.db.models import manager
from django.db.models import Avg
from django.utils import timezone
from django.core.validators import RegexValidator
from django.contrib.auth.models import AbstractUser, BaseUserManager

MODEL = [
    ("chevrolet_cobalt", "Chevrolet Cobalt"),
    ("chevrolet_damas", "Chevrolet Damas"),
    ("chevrolet_tracker", "Chevrolet Tracker"),
    ("chevrolet_onix", "Chevrolet Onix"),
    ("chevrolet_labo", "Chevrolet Labo"),
    ("chevrolet_lacetti", "Chevrolet Lacetti"),
    ("kia_sonet", "KIA Sonet"),
    ("byd_song_plus_champion", "BYD Song Plus Champion"),
    ("byd_chazor", "BYD Chazor"),
    ("chery_tiggo", "Chery Tiggo"),
]

COLOR = [
    ("white", "White"),
    ("smoky", "Smoky"),
    ("dark_gray", "Dark Gray"),
    ("silver", "Silver"),
    ("pearl_gray", "Pearl-Gray"),
    ("black", "Black"),
    ("pearl_brown", "Pearl-Brown"),
    ("burnt_coconut", "Burnt Coconut"),
    ("glossy_gray", "Glossy Gray"),
    ("dark_turquoise", "Dark Turquoise"),
]

STATUS_CAR = [
    ("budget", "Budget"),
    ("premium", "Premium"),
    ("crossovers", "Crossovers"),
    ("suvs", "SUVs"),
    ("minivans", "Minivans"),
    ("pickup_trucks", "Pickup trucks"),
]

USER_ROLES = [
    ("superadmin", "SuperAdmin"),
    ("admin", "Admin"),
    ("manager", "Manager"),
    ("user", "User"),
]

STATUS = [
    ("active", "Active"),
    ("pending", "Pending"),
    ("busy", "Busy"),
]

class UserManager(BaseUserManager):
    """
    create_user: qaysi ma'lumot berilganiga qarab user yaratadi:
    - agar phone + password bo'lsa odatiy ro'yhatdan o'tqazish
    - agar telegram_id berilsa: tg user yaratiladi parolsiz
    - kamida birini berish talab qilinadi
    """
    use_in_migrations = True

    def _create_user(self, username, phone, password, **extra_fields):
        if not phone:
            raise ValueError("Phone required")
        
        if not username:
            username = phone

        user = self.model(username = username, phone=phone, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password() #Telegram id bilan auto login uchun kk
        user.save()
        return user

    def create_user(self, phone, telegram_id, password = None, username = None, **extra_fields):
        """
        Yaratadi:
        - agar phone berilgan bo'lsa: username ni phone qilib oladi(yoki berilgan username) va password bo'lishini kutadi(Mobil version uchun)
        - agar telegram_id berilgan bo'lsa: username ni 'tg_<telegram_id>' qiladi, password ni unusable qiladi(Telegram orqali authentifikatsiya uchun)
        - agar ikkala ma'lumot ham bo'lsa: phone+password prioritet
        """
        if telegram_id:
            username_final = username or f"tg_{telegram_id}"
            extra_fields.setdefault("telegram_id", telegram_id)
            return self._create_user(username_final, phone, None, **extra_fields)
        
        #Mobil versiya uchun
        if not password:
            raise ValueError("Password is required")
        
        username_final = username or phone
        return self._create_user(username_final, phone, password, **extra_fields)
    
    def create_superuser(self, phone, password=None, username=None, telegram_id=None, **extra_fields):
        """Super User yaratish"""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "superadmin")

        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser must have is_staff = True")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_superuser = True")
        
        username_final = username or (f"tg_{telegram_id}" if telegram_id else phone)
        if telegram_id and not password:
            extra_fields.setdefault("telegram_id", telegram_id)
            return self._create_user(username_final, phone, None, **extra_fields)
        return self._create_user(username_final, phone, password, **extra_fields)
    
    def create_admin(self, phone, password=None, username=None, telegram_id=None, **extra_fields):
        """Admin(company egasi) ni yaratish funksiyasi"""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "admin")

        username_final = username or (f"tg_{telegram_id}" if telegram_id else phone)
        if telegram_id and not password:
            extra_fields.setdefault("telegram_id", telegram_id)
            return self._create_user(username_final, phone, None, **extra_fields)
        return self._create_user(username_final, phone, password, **extra_fields)
    
    def create_manager(self, phone, password=None, username=None, telegram_id=None, **extra_fields):
        """Manager(company ishchilari) ni yaratish funksiyasi"""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("role", "manager")

        username_final = username or (f"tg_{telegram_id}" if telegram_id else phone)
        if telegram_id and not password:
            extra_fields.setdefault("telegram_id", telegram_id)
            return self._create_user(username_final, phone, None, **extra_fields)
        return self._create_user(username_final, phone, password, **extra_fields)
    

class Company(models.Model):
    name = models.CharField(max_length=500)
    created_at = models.DateField(auto_now=True)
    owner = models.ForeignKey(
        'User.User',
        on_delete=models.CASCADE,
        limit_choices_to={"role":'admin'},
        related_name="owned_companies",
        help_text="Bu kompaniya egasi(Admin)"
    )

    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"
        permissions = [
            ("can_view_company_data", "Can view company data"),
            ("can_manage_company", "Can manage company"),
        ]

    def __str__(self):
        return self.name
    

# Har bir kompaniya uchun haftalik ish jadvali
class CompanyWorkDay(models.Model):
    DAYS = [
        ("mon", "Dushanba"),
        ("tue", "Seshanba"),
        ("wed", "Chorshanba"),
        ("thu", "Payshanba"),
        ("fri", "Juma"),
        ("sat", "Shanba"),
        ("sun", "Yakshanba"),
    ]
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="work_days")
    day = models.CharField(max_length=10, choices=DAYS)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    is_working = models.BooleanField(default=True)
    is_24_7 = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Company Work Day"
        verbose_name_plural = "Company Work Days"
        unique_together = ("company", "day")

    def __str__(self):
        if self.is_24_7:
            return f"{self.company.name} — {self.get_day_display()}: 24/7"
        if not self.is_working:
            return f"{self.company.name} — {self.get_day_display()}: Dam olish"
        return f"{self.company.name} — {self.get_day_display()}: {self.start_time}–{self.end_time}"


class User(AbstractUser):
    phone_regex = RegexValidator(
        regex=r'^\+?\d{9,15}$',
        message="Telefon raqamini +9989XXXXXXXX kabi kiriting!"
    )
    phone = models.CharField(validators=[phone_regex],max_length=200, unique=True)
    phone_tg = models.CharField(null=True, blank=True)                                      #User da tgda boshqa nomer bo'lsa startni bosganda shu yerga tushadi
    telegram_id = models.BigIntegerField(unique= True, null=True, blank=True)
    full_name = models.TextField(null = True, blank = True)
    age = models.IntegerField(null = True, blank = True)
    address = models.TextField(null = True, blank = True)
    tg_nick = models.CharField(max_length=200, null = True, blank = True)
    driver_litsence = models.FileField(null = True, blank = True)
    created_at = models.DateField(auto_now=True)
    updated_at = models.DateField(auto_now=True)
    company = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees',
        limit_choices_to={"role":"admin"}, # bunda barcha user lardan faqat company larni filter qilib beradi
        help_text="Foydalanuvchining ishlaydigan kompaniyasi(adminga ishora qiladi)"
    )
    role = models.CharField(max_length=20, choices=USER_ROLES, default='user')
    code = models.CharField(max_length=10, null=True, blank=True, help_text="So‘nggi yuborilgan OTP kodi")
    is_phone_verified = models.BooleanField(default=False, help_text="Telefon raqami SMS orqali tasdiqlangan")
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='custom_user_set',
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='custom_user_permissions_set',
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions'
    )
    objects = UserManager()
    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        permissions = [
            ("can_create_order", "Can create order"),
            ("can_delete_own_order", "Can delete own order"),
        ]
    
    def __str__(self):
        return self.full_name or self.username or f"tg:{self.telegram_id} - {self.tg_nick}"
    

class ValidatedCode(models.Model):
    """
    Ushbu model foydalanuvchiga yuborilgan SMS kodni saqlaydi.
    Kodni kiritishlar sonini va validatsiya holatini kuzatadi.
    """
    phone_regex = RegexValidator(
        regex=r'^\+?\d{9,15}$',
        message="Telefon raqamini +9989XXXXXXXX kabi kiriting!"
    )
    phone = models.CharField(validators=[phone_regex], max_length=15, unique=True)
    code = models.CharField(max_length=9, blank=True, null=True)
    count = models.IntegerField(default=0, help_text='Kodni kiritishlar soni:')
    validated = models.BooleanField(default=False, help_text="Shaxsiy kabinetingizni yaratishingiz mumkin!")

    def __str__(self):
        return f"{self.phone} - {'✅' if self.validated else '❌'}"


class Verification(models.Model):
    """
    SMS orqali yuborilgan tasdiqlash kodi.
    Foydalanuvchi ro‘yxatdan o‘tishda yoki telefon raqamini almashtirganda ishlatiladi.
    """
    STATUS = (
        ('send', 'send'),
        ('confirmed', 'confirmed'),
    )

    phone = models.CharField(max_length=15, unique=True)
    verify_code = models.SmallIntegerField()
    is_verified = models.BooleanField(default=False)
    step_reset = models.CharField(max_length=10, null=True, blank=True, choices=STATUS)
    step_change_phone = models.CharField(max_length=30, null=True, blank=True, choices=STATUS)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.phone} --- {self.verify_code}"
    
    
class Manager(models.Model):
    user = models.ForeignKey(
        'User.User',
        on_delete = models.CASCADE,
        related_name="managers",
        limit_choices_to={"role":"manager"},
        help_text="Faqat manager roliga ega foydalanuvchilar tanlanadi",
    )
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="managers")
    role = models.CharField(choices = USER_ROLES, max_length=500)
    work_time = models.CharField(max_length = 500)
    rate = models.IntegerField()
    status = models.CharField(choices = STATUS, max_length=500)
    approwed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approwed_managers",
        limit_choices_to={"role":"superadmin"},
        help_text="Superadmin tomonidan tasdiqlangan"
    )
    
    class Meta:
        verbose_name = "Manager"
        verbose_name_plural = "Managers"
        permissions = [
            ("can_manage_orders", "can manage company orders"),
        ]

    def __str__(self):
        return f"{self.user.full_name} | {self.company}"
    

class Image(models.Model):
    image = models.FileField(upload_to = 'images/')

    class Meta:
        verbose_name = "Image"
        verbose_name_plural = "Images"
        permissions = [
            ("can_manage_images", "Can manage images"),
        ]
    

class Car(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="cars")
    car_model = models.CharField(choices = MODEL, max_length=500)
    car_name = models.CharField(null = True, blank = True, max_length=500)
    car_number = models.CharField(null = True, blank = True, max_length=500)
    car_color = models.CharField(choices = COLOR, max_length=500)
    car_image = models.ForeignKey(Image, on_delete=models.CASCADE)
    tex_pasport = models.FileField(upload_to='tex_pasports/')
    status_busy = models.BooleanField(default = False)
    status_car = models.CharField(choices = STATUS_CAR, max_length=500)
    baggage = models.CharField(max_length = 200)
    Transmission = models.BooleanField(default = False)     # mashinani yetqazib berish xizmati
    conditioner = models.BooleanField(default = False)      # moshinada konditsioner bor yo'qligi
    Collectable = []

    class Meta:
        verbose_name = "Car"
        verbose_name_plural = "Cars"
        permissions = [
            ("can_view_company_cars", "Can view company cars"),
            ("can_manage_cars", "Can manage cars"),
        ]

    def __str__(self):
        return self.car_name
    

class Order(models.Model):
    user = models.ForeignKey('User.User', on_delete = models.CASCADE, related_name = "order_user")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='orders')
    driver = models.BooleanField(default = False)
    manager = models.ForeignKey(Manager, on_delete = models.SET_NULL, null=True, blank=True, related_name = "order_manager")
    car = models.ForeignKey(Car, on_delete = models.CASCADE)
    start_time = models.DateTimeField(default=timezone.now)  # e.g. 2026-10-10 12:00
    end_time = models.DateTimeField(default=timezone.now)    # e.g. 2026-10-12 15:00
    location_from = models.TextField(null =True, blank=True)
    location_to = models.TextField(null =True, blank=True)
    cost = models.FloatField()
    status = models.CharField(choices = STATUS, max_length=500)
    with_driver = models.BooleanField(default = False)

    class Meta:
        permissions = [
            ("can_view_company_orders", "Can view company orders"),
            ("can_manage_orders", "Can manage orders")
        ]

    def __str__(self):
        return f"{self.diedline} da {self.driver.full_name}"


class Rate(models.Model):
    user = models.ForeignKey('User.User', on_delete = models.CASCADE)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='rates_company')
    manager = models.ForeignKey(Manager, on_delete = models.CASCADE, related_name='rates_manager')
    rate_manager = models.FloatField()
    rate_company = models.FloatField()
    comment = models.TextField(null = True, blank = True)
    created_at = models.DateField(auto_now=True)

    class Meta:
        verbose_name = "Rate"
        verbose_name_plural = "Rates"
        permissions = [
            ("can_view_company_rates", "Can view company rates"),
            ("can_view_manager_rates", "Can view manager rates"),
            ("can_manage_rates", "Can manage rates"),
        ]

    def __str__(self):
        return f"{self.user.full_name} - {self.company.name} - {self.manager.user.full_name}"
    
    def calculate_rate_company(self):
        """
        Ushbu kompaniyaga tegishli barcha managerlarning rate_manager larini olib,
        o‘rtacha qiymatni hisoblaydi va joriy obyektning rate_company qiymatini yangilaydi.
        """
        from django.db.models import Avg

        avg_rate = Rate.objects.filter(company=self.company).aggregate(avg=Avg('rate_manager'))['avg']
        if avg_rate is not None:
            self.rate_company = round(float(avg_rate), 2)
            self.save(update_fields=['rate_company'])
        return self.rate_company

    def calculate_rate_manager(self):
        """
        Ushbu manager uchun barcha userlar tomonidan berilgan rate_manager larni olib,
        o‘rtacha qiymatni hisoblaydi va joriy obyektning rate_manager qiymatini yangilaydi.
        """
        avg_rate = Rate.objects.filter(manager=self.manager).aggregate(avg=Avg('rate_manager'))['avg']
        if avg_rate is not None:
            self.rate_manager = round(float(avg_rate), 2)
            self.save(update_fields=['rate_manager'])
        return self.rate_manager
    
    def save(self, *args, **kwargs):
        """
        Model saqlanganda avtomatik ravishda manager va company uchun o‘rtacha baholarni hisoblaydi.
        """
        super().save(*args, **kwargs)  # avval obyektni saqlab qo'yamiz
        # So‘ng o‘rtacha reytinglarni yangilaymiz
        avg_manager = self.calculate_rate_manager()
        avg_company = self.calculate_rate_company()

        # Obyektdagi qiymatlarni yangilab, qayta saqlaymiz
        if self.rate_manager != avg_manager or self.rate_company != avg_company:
            self.rate_manager = avg_manager
            self.rate_company = avg_company
            super().save(update_fields=['rate_manager', 'rate_company'])



class Chat(models.Model):
    user = models.ForeignKey('User.User', on_delete=models.CASCADE, related_name='user_chats')
    manager = models.ForeignKey('Manager', on_delete=models.CASCADE, related_name='manager_chats')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Chat"
        verbose_name_plural = "Chats"
        permissions = [
            ("can_view_company_chats", "Can view company chats"),   
            ("can_view_manager_chats", "Can view manager chats"),
            ("can_manage_chats", "Can manage chats"),
        ]

    def __str__(self):
        return f"{self.user.full_name} ↔ {self.manager.user.full_name}"


class ChatMessage(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.full_name}: {self.message[:30]}"

class Notification(models.Model):
    user = models.ForeignKey('User.User', on_delete = models.CASCADE)
    manager = models.ForeignKey(Manager, on_delete = models.CASCADE, related_name='notifications')
    title = models.TextField()
    message = models.TextField()
    is_read = models.BooleanField(default = False)
    created_at = models.DateField(auto_now=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        permissions = [
            ("can_view_company_notifications", "Can view company notifications"),  
            ("can_view_manager_notifications", "Can view manager notifications"),
            ("can_manage_notifications", "Can manage notifications"),
        ]

    def __str__(self):
        return f"{self.user.full_name} - {self.manager.user.full_name}"

# Keyinchalik Driver ham qo'shiladi hozircha kkmas bu