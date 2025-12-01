from rest_framework import serializers

from .models import Product, Order, OrderItem, UserAdvanceAccess


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "description", "tier", "price_cents", "is_active", "paypal_plan_id"]


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "product", "quantity"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "user", "paypal_order_id", "status", "created_at", "updated_at", "items"]


class UserAdvanceAccessSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAdvanceAccess
        fields = ["id", "user", "tier", "granted_at"]
