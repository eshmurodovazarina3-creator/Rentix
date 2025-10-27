from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

Model = [
    'Chevrolet Cobalt', 
    'Chevrolet Damas', 
    'Chevrolet Tracker',
    'Chevrolet Onix', 
    'Chevrolet Labo' ,
    'Chevrolet Lacetti', 
    'KIA Sonet' ,
    'BYD Song Plus Champion', 
    'BYD Chazor', 
    'Chery Tiggo',
    'Chery Tiggo'
]

Color = [
    'White',
    'Smoky' ,
    'Dark Gray' ,
    'Silver' ,
    'Pearl‑Gray' ,
    'Black', 
    'Pearl‑Brown',
    'Burnt Coconut' ,
    'Glossy Gray' ,
    'Dark Turquoise'
]

Status_car = [
    'Budget',
    'Premium',
    'Crossovers',
    'SUVs',
    'Minivans',
    'Pickup trucks'
]

USER_ROLES = [
    ("superadmin", "SuperAdmin"),
    ("admin", "Admin"),
    ("manager", "Manager"),
    ("user", "User"),
]

Status = [
    'active',
    'pending',
    'busy'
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
        'users.User',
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


class User(AbstractUser):
    phone = models.CharField(max_length=200, unique=True)
    telegram_id = models.BigIntegerField(unique= True, null=True, blank=True)
    full_name = models.TextField()
    age = models.IntegerField()
    address = models.TextField()
    tg_nick = models.CharField(max_length=200)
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
    objects = UserManager()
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
    
    

class Manager(models.Model):
    user = models.ForeignKey(
        'users.User',
        on_delete = models.CASCADE,
        related_name="managers",
        limit_choices_to={"role":"manager"},
        help_text="Faqat manager roliga ega foydalanuvchilar tanlanadi",
    )
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="managers")
    role = models.CharField(choices = USER_ROLES, max_length=500)
    work_time = models.CharField(max_length = 500)
    rate = models.IntegerField()
    status = models.CharField(choices = Status, max_length=500)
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
        return f"{self.user.name} | {self.company}"
    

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
    car_model = models.CharField(choices = Model, max_length=500)
    car_name = models.CharField(null = True, blank = True, max_length=500)
    car_number = models.CharField(null = True, blank = True, max_length=500)
    car_color = models.CharField(choices = Color, max_length=500)
    car_image = models.ForeignKey(Image, on_delete=models.CASCADE)
    tex_pasport = models.FileField(upload_to='tex_pasports/')
    status_busy = models.BooleanField(default = False)
    status_car = models.CharField(choices = Status_car, max_length=500)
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
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='orders')
    driver = models.ForeignKey('users.User', on_delete = models.CASCADE)
    manager = models.ForeignKey(Manager, on_delete = models.SET_NULL, null=True, blank=True)
    car = models.ForeignKey(Car, on_delete = models.CASCADE)
    date = models.DateField()
    diedline = models.DateTimeField()
    cost = models.FloatField()
    status = models.CharField(choices = Status, max_length=500)
    with_driver = models.BooleanField(default = False)

    class Meta:
        permissions = [
            ("can_view_company_orders", "Can view company orders"),
            ("can_manage_orders", "Can manage orders")
        ]

    def __str__(self):
        return f"{self.diedline} da {self.driver.full_name}"


