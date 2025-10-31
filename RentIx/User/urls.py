from django.urls import path
from .views import (
    PhoneView, CodeView, ValidatedcodeView, OrderPageView, CreateOrderView, OrderChangeView,
    AvailableCarsView, CreateAdminView
)

urlpatterns = [
    path('phone/', PhoneView.as_view(), name='phone'),
    path('code/', CodeView.as_view(), name='code'),
    path('validatedcode/', ValidatedcodeView.as_view(), name='validatedcode'),
    path("orderpage/", OrderPageView.as_view(), name = "orderpage"),
    path("create_order/", CreateOrderView.as_view(), name = "createorder"),
    path("orderchage/", OrderChangeView.as_view(), name = "orderchange"),
    path("filtercar/", AvailableCarsView.as_view(), name = "filtercar"),
    path('createadmin/', CreateAdminView.as_view(), name = "createadmin"),
]