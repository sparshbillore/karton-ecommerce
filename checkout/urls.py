from checkout import views
from django.urls import path
from .views import *


urlpatterns = [
    path('create-checkout-session/' , CreateCheckoutSession.as_view()), 
    path('webhook-test/' , WebHook.as_view()),
    path('webhook/', WebHook.as_view()),
    path('session-status/', CheckoutSessionStatus.as_view()),
]