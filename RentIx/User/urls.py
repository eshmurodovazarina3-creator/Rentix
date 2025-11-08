from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from .views import (
    # Auth & Registration
    PhoneView, CodeView, ValidatedcodeView, RegisterView,
    GoogleRegisterView, GoogleCallbackView,GetUserTokenView,

    # User
    UserProfilView,

    # Order
    OrderPageView, OrderCreateView, GetOwnAllOrderView, OrderChangeView,

    # Car
    CarCreateView, AvailableCarsView, GetAllCarView, CarCRUDView,

    # Admin & Manager
    CreateAdminView, CompanyWorkDayCRUDView, CreateManagerView, ManagerCRUDView,

    # Rate
    CreateRateView,

    # Chat & Notifications
    ChatViewSet, ChatMessageViewSet, NotificationViewSet,
)

# Router for ViewSets
router = DefaultRouter()
router.register(r'chats', ChatViewSet, basename='chat')
router.register(r'messages', ChatMessageViewSet, basename='chat-message')
router.register(r'notifications', NotificationViewSet, basename='notification')


urlpatterns = [
    # 🔹 Registration & Auth
    path('phone/', PhoneView.as_view(), name='phone'),
    path('code/', CodeView.as_view(), name='code'),
    path('validatedcode/', ValidatedcodeView.as_view(), name='validatedcode'),
    path("user-register/", RegisterView.as_view(), name="register-user"),
    path('token/', GetUserTokenView.as_view(), name = "get-token"),

    # 🔹 User profile
    path("user-profile/<int:pk>/", UserProfilView.as_view(), name="user-profile"),

    # 🔹 Orders
    path("orderpage/", OrderPageView.as_view(), name="orderpage"),
    path("create-order/", OrderCreateView.as_view(), name="create-order"),
    path("orders/", GetOwnAllOrderView.as_view(), name="user-orders"),
    path("order/<int:pk>/", OrderChangeView.as_view(), name="order-detail"),

    # 🔹 Cars
    path("create-car/", CarCreateView.as_view(), name="create-car"),
    path("cars/", GetAllCarView.as_view(), name="get-all-cars"),
    path("car/<int:pk>/", CarCRUDView.as_view(), name="car-crud"),
    path("filter-car/", AvailableCarsView.as_view(), name="filter-car"),

    # 🔹 Admin & Manager
    path("companies/", CreateAdminView.as_view(), name="create-admin"), 
    path("companies/<int:pk>/", CreateAdminView.as_view(), name="create-admin"), 
    path("companies/<int:company_id>/workdays/", CompanyWorkDayCRUDView.as_view(), name="admin-crud"),  # list, create
    path("workdays/<int:pk>/", CompanyWorkDayCRUDView.as_view(), name="admin-crud"),
    path('create-manager/', CreateManagerView.as_view(), name="create-manager"),
    path('manager-crud/<int:pk>/', ManagerCRUDView.as_view(), name="manager-crud"),

    # 🔹 Google OAuth
    path('api/auth/google/start/', GoogleRegisterView.as_view(), name='google-start'),
    path('api/auth/google/callback/', GoogleCallbackView.as_view(), name='google-callback'),

    # 🔹 Ratings
    path("rate/", CreateRateView.as_view(), name="create-rate"),

    # 🔹 Include router endpoints (Chat, Message, Notification)
    path('', include(router.urls)),

    # Token endpoints
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
