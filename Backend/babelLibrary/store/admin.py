from django.contrib import admin

from .models import Product, Order, OrderItem, UserAdvanceAccess


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "tier", "price_cents", "is_active")
    list_filter = ("tier", "is_active")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("paypal_order_id", "user", "status", "created_at")
    list_filter = ("status",)
    inlines = [OrderItemInline]


@admin.register(UserAdvanceAccess)
class UserAdvanceAccessAdmin(admin.ModelAdmin):
    list_display = ("user", "tier", "granted_at")
    list_filter = ("tier",)
