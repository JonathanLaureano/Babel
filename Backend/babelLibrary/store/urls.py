from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ProductViewSet, paypal_webhook, my_access, simulate_purchase, cancel_subscription, create_paypal_subscription, activate_subscription

router = DefaultRouter()
router.register(r"products", ProductViewSet, basename="product")

urlpatterns = [
    path("", include(router.urls)),
    path("paypal/webhook/", paypal_webhook, name="paypal-webhook"),
    path("paypal/create-subscription/", create_paypal_subscription, name="paypal-create-subscription"),
    path("paypal/activate-subscription/", activate_subscription, name="paypal-activate-subscription"),
    path("me/access", my_access, name="store-my-access"),
    path("me/cancel", cancel_subscription, name="store-cancel-subscription"),
    path("simulate-purchase", simulate_purchase, name="store-simulate-purchase"),
]
