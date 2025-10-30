from django.urls import path
from .views import (
    PhoneView, CodeView, ValidatedcodeView
)

urlpatterns = [
    path('phone/', PhoneView.as_view(), name='phone'),
    path('code/', CodeView.as_view(), name='code'),
    path('validatedcode/', ValidatedcodeView.as_view(), name='validatedcode'),
]