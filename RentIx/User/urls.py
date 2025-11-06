from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    PhoneView, CodeView, ValidatedcodeView, RegisterView, UserProfilView, OrderPageView, CreateOrderView, OrderChangeView,
    CarCreateView, AvailableCarsView, CreateAdminView, AdminCRUDView, CreateManagerView, ManagerCRUDView,
    GoogleRegisterView, GoogleCallbackView, CreateRateView, ChatViewSet, ChatMessageViewSet,
    NotificationViewSet,
)

urlpatterns = [
    path('phone/', PhoneView.as_view(), name='phone'),
    path('code/', CodeView.as_view(), name='code'),
    path('validatedcode/', ValidatedcodeView.as_view(), name='validatedcode'),
    path("user-register", RegisterView.as_view(), name = "register-user"),
    path("user-profil/<int:pk>/", UserProfilView.as_view(), name = "user-profil"),
    path("orderpage/", OrderPageView.as_view(), name = "orderpage"),
    path("create_order/", CreateOrderView.as_view(), name = "createorder"),
    path("orderchage/", OrderChangeView.as_view(), name = "orderchange"),
    path("createcar/", CarCreateView.as_view(), name = "createcar"),
    path("filtercar/", AvailableCarsView.as_view(), name = "filtercar"),
    path('createadmin/', CreateAdminView.as_view(), name = "createadmin"),
    path('admin-crud/<int:pk>/', AdminCRUDView.as_view(), name = "admin-crud"),
    path('createmanager/', CreateManagerView.as_view(), name = "createmanager"),
    path('manager-crud/<int:pk>/', ManagerCRUDView.as_view(), name = "manager-crud"),
    path('api/auth/google/start/', GoogleRegisterView.as_view(), name='google_start'),
    path('api/auth/google/callback/', GoogleCallbackView.as_view(), name='google_callback'),
    path("commit/", CreateRateView.as_view(), name = "create-comments"),
]


router = DefaultRouter()
router.register(r'chats', ChatViewSet)
router.register(r'messages', ChatMessageViewSet)
router.register(r'notifications', NotificationViewSet, basename='notification')

urlpatterns = router.urls