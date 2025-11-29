from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Product, Order, OrderItem, UserAdvanceAccess, ChapterAdvanceTier
from .serializers import ProductSerializer


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def paypal_webhook(request):
    """
    Handle PayPal webhook notifications.

    Expected payload contains `resource` with `id` (paypal_order_id) and `custom_id`.
    We treat `custom_id` as `<user_id>:<product_id>` to avoid storing customer info.
    """
    data = request.data

    try:
        resource = data.get("resource") or {}
        paypal_order_id = resource.get("id")
        custom_id = resource.get("custom_id")
        event_type = data.get("event_type")

        if not paypal_order_id or not custom_id:
            return Response({"detail": "Missing resource.id or resource.custom_id"}, status=status.HTTP_400_BAD_REQUEST)

        # custom_id format: "<user_id>:<product_id>"
        parts = str(custom_id).split(":")
        if len(parts) != 2:
            return Response({"detail": "Invalid custom_id format"}, status=status.HTTP_400_BAD_REQUEST)
        user_id, product_id = parts

        product = get_object_or_404(Product, pk=product_id, is_active=True)

        # Only grant on completed events
        completed_events = {
            "PAYMENT.CAPTURE.COMPLETED",
            "CHECKOUT.ORDER.APPROVED",
        }
        if event_type not in completed_events:
            return Response({"detail": "Event not a completion"}, status=status.HTTP_202_ACCEPTED)

        with transaction.atomic():
            order, _ = Order.objects.get_or_create(
                paypal_order_id=paypal_order_id,
                defaults={"user_id": user_id, "status": "completed"},
            )
            if order.status != "completed":
                order.status = "completed"
                order.save(update_fields=["status", "updated_at"])

            OrderItem.objects.get_or_create(order=order, product=product, defaults={"quantity": 1})

            # Grant or upgrade user access for the purchased tier
            access, created = UserAdvanceAccess.objects.update_or_create(
                user_id=user_id,
                defaults={"tier": product.tier}
            )
            action = "granted" if created else "upgraded"

        return Response({"detail": f"Access {action}", "tier": product.tier}, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def my_access(request):
    """Return the current user's active tier and all accessible tiers."""
    try:
        access = UserAdvanceAccess.objects.get(user=request.user)
        
        # Check if subscription is still active
        if not access.is_active:
            return Response({
                "tier": None,
                "tiers": [],
                "tier_display": None,
                "expired": True,
                "expired_at": access.expires_at
            })
        
        # Get all tiers that the user has access to (current tier and all lower tiers)
        user_tier_value = ChapterAdvanceTier.get_tier_value(access.tier)
        accessible_tiers = [
            tier_choice[0] 
            for tier_choice in ChapterAdvanceTier.choices 
            if ChapterAdvanceTier.get_tier_value(tier_choice[0]) <= user_tier_value
        ]
        
        return Response({
            "tier": access.tier,
            "tiers": accessible_tiers,
            "tier_display": access.get_tier_display(),
            "granted_at": access.granted_at,
            "updated_at": access.updated_at,
            "expires_at": access.expires_at,
            "cancelled_at": access.cancelled_at,
            "is_cancelled": access.is_cancelled
        })
    except UserAdvanceAccess.DoesNotExist:
        return Response({"tier": None, "tiers": [], "tier_display": None})


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def simulate_purchase(request):
    """
    Simulate a purchase for testing (temporary endpoint for dev).
    Grants or upgrades user access to the specified tier.
    """
    from django.utils import timezone
    from datetime import timedelta
    
    tier = request.data.get("tier")
    
    if tier not in [choice[0] for choice in ChapterAdvanceTier.choices]:
        return Response(
            {"detail": "Invalid tier. Must be one of: 5, 15, 50"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Calculate expiry date (30 days from now)
    expires_at = timezone.now() + timedelta(days=30)
    
    # Get current access if exists
    try:
        current_access = UserAdvanceAccess.objects.get(user=request.user)
        old_tier = current_access.tier
        
        # Check if this is an upgrade, downgrade, or same
        if ChapterAdvanceTier.is_higher_tier(tier, old_tier):
            action = "upgraded"
        elif ChapterAdvanceTier.is_higher_tier(old_tier, tier):
            action = "downgraded"
        else:
            action = "unchanged"
        
        # Update the tier and reset cancellation/expiry
        current_access.tier = tier
        current_access.expires_at = expires_at
        current_access.cancelled_at = None  # Reset cancellation on new purchase
        current_access.save()
        created = False
    except UserAdvanceAccess.DoesNotExist:
        # Create new access
        UserAdvanceAccess.objects.create(
            user=request.user,
            tier=tier,
            expires_at=expires_at
        )
        action = "granted"
        created = True
    
    return Response({
        "detail": f"Access {action}",
        "tier": tier,
        "created": created,
        "expires_at": expires_at
    }, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def cancel_subscription(request):
    """
    Cancel the user's subscription.
    Access remains active until the original 30-day period expires.
    """
    from django.utils import timezone
    from datetime import timedelta
    
    try:
        access = UserAdvanceAccess.objects.get(user=request.user)
        
        if access.cancelled_at:
            return Response(
                {"detail": "Subscription is already cancelled", "expires_at": access.expires_at},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Mark as cancelled
        access.cancelled_at = timezone.now()
        
        # If no expiry set yet, set it to 30 days from grant date
        if not access.expires_at:
            access.expires_at = access.granted_at + timedelta(days=30)
        
        access.save()
        
        return Response({
            "detail": "Subscription cancelled",
            "tier": access.tier,
            "expires_at": access.expires_at,
            "cancelled_at": access.cancelled_at
        }, status=status.HTTP_200_OK)
        
    except UserAdvanceAccess.DoesNotExist:
        return Response(
            {"detail": "No active subscription found"},
            status=status.HTTP_404_NOT_FOUND
        )
