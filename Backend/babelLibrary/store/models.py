from django.conf import settings
from django.db import models


class ChapterAdvanceTier(models.TextChoices):
    FIVE = "5", "5 chapters ahead"
    FIFTEEN = "15", "15 chapters ahead"
    FIFTY = "50", "50 chapters ahead"
    
    @classmethod
    def get_tier_value(cls, tier):
        """Return numeric value for tier comparison."""
        tier_values = {
            cls.FIVE: 5,
            cls.FIFTEEN: 15,
            cls.FIFTY: 50,
        }
        return tier_values.get(tier, 0)
    
    @classmethod
    def is_higher_tier(cls, tier1, tier2):
        """Check if tier1 is higher than tier2."""
        return cls.get_tier_value(tier1) > cls.get_tier_value(tier2)
    
    @classmethod
    def has_access_to_tier(cls, user_tier, required_tier):
        """Check if user_tier grants access to required_tier."""
        return cls.get_tier_value(user_tier) >= cls.get_tier_value(required_tier)


class Product(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    tier = models.CharField(max_length=2, choices=ChapterAdvanceTier.choices)
    price_cents = models.PositiveIntegerField()  # Store minor units to avoid float
    is_active = models.BooleanField(default=True)
    paypal_plan_id = models.CharField(max_length=128, blank=True, help_text="PayPal subscription plan ID")

    def __str__(self):
        return f"{self.name} ({self.get_tier_display()})"


class Order(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")
    paypal_order_id = models.CharField(max_length=128, unique=True)
    status = models.CharField(max_length=32, default="created")  # created, completed, refunded, failed
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order {self.id} - {self.status}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.product} x{self.quantity}"


class UserAdvanceAccess(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="advance_access",
        primary_key=True
    )
    tier = models.CharField(max_length=2, choices=ChapterAdvanceTier.choices)
    granted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True, help_text="When subscription expires (30 days after grant or cancellation)")
    cancelled_at = models.DateTimeField(null=True, blank=True, help_text="When user cancelled their subscription")
    paypal_subscription_id = models.CharField(max_length=128, blank=True, null=True, help_text="PayPal subscription ID for tracking")

    class Meta:
        db_table = 'useradvanceaccess'

    def __str__(self):
        return f"{self.user} -> {self.get_tier_display()}"
    
    @property
    def is_active(self):
        """Check if subscription is currently active."""
        from django.utils import timezone
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True
    
    @property
    def is_cancelled(self):
        """Check if subscription has been cancelled (but may still be active until expiry)."""
        return self.cancelled_at is not None
    
    def has_access_to(self, required_tier):
        """Check if this user's tier grants access to the required tier."""
        return ChapterAdvanceTier.has_access_to_tier(self.tier, required_tier)
    
    def can_upgrade_to(self, new_tier):
        """Check if the new tier is an upgrade from current tier."""
        return ChapterAdvanceTier.is_higher_tier(new_tier, self.tier)
