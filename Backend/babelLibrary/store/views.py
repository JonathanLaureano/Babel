from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from datetime import timedelta

from .models import Product, Order, OrderItem, UserAdvanceAccess, ChapterAdvanceTier
from .serializers import ProductSerializer
from .paypal_service import PayPalService


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def create_paypal_subscription(request):
    """
    Create a PayPal subscription for a product.
    Returns the subscription ID and approval URL for the frontend.
    """
    product_id = request.data.get('product_id')
    
    if not product_id:
        return Response(
            {"detail": "product_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        product = Product.objects.get(pk=product_id, is_active=True)
    except Product.DoesNotExist:
        return Response(
            {"detail": "Product not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    
    if not product.paypal_plan_id:
        return Response(
            {"detail": "Product does not have a PayPal plan configured"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create return and cancel URLs
    return_url = request.data.get('return_url', 'http://localhost:4200/store')
    cancel_url = request.data.get('cancel_url', 'http://localhost:4200/store')
    
    # Create subscription with PayPal
    paypal_service = PayPalService()
    result = paypal_service.create_subscription_order(
        plan_id=product.paypal_plan_id,
        user_id=request.user.user_id,
        product_id=product.id,
        return_url=return_url,
        cancel_url=cancel_url
    )
    
    if not result['success']:
        return Response(
            {"detail": result.get('error', 'Failed to create subscription')},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    # Find approval URL from links
    approval_url = None
    for link in result.get('links', []):
        if link.get('rel') == 'approve':
            approval_url = link.get('href')
            break
    
    return Response({
        "subscription_id": result['subscription_id'],
        "approval_url": approval_url,
        "status": result['status']
    }, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def paypal_webhook(request):
    """
    Handle PayPal webhook notifications for subscriptions.
    Handles subscription activation, payment completed, and cancellation events.
    """
    data = request.data
    event_type = data.get("event_type")
    
    try:
        # Handle subscription events
        if event_type == "BILLING.SUBSCRIPTION.ACTIVATED":
            return handle_subscription_activated(data)
        elif event_type == "PAYMENT.SALE.COMPLETED":
            return handle_payment_completed(data)
        elif event_type == "BILLING.SUBSCRIPTION.CANCELLED":
            return handle_subscription_cancelled(data)
        elif event_type == "BILLING.SUBSCRIPTION.SUSPENDED":
            return handle_subscription_suspended(data)
        elif event_type == "BILLING.SUBSCRIPTION.EXPIRED":
            return handle_subscription_expired(data)
        else:
            return Response(
                {"detail": f"Event type {event_type} not handled"},
                status=status.HTTP_202_ACCEPTED
            )
    
    except Exception as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


def handle_subscription_activated(data):
    """Handle subscription activation event."""
    resource = data.get("resource", {})
    subscription_id = resource.get("id")
    custom_id = resource.get("custom_id")
    
    if not subscription_id or not custom_id:
        return Response(
            {"detail": "Missing subscription_id or custom_id"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Parse custom_id: "<user_id>:<product_id>"
    parts = str(custom_id).split(":")
    if len(parts) != 2:
        return Response(
            {"detail": "Invalid custom_id format"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user_id, product_id = parts
    
    try:
        product = Product.objects.get(pk=product_id, is_active=True)
    except Product.DoesNotExist:
        return Response(
            {"detail": "Product not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Grant access
    with transaction.atomic():
        # Create or update access
        access, created = UserAdvanceAccess.objects.update_or_create(
            user_id=user_id,
            defaults={
                "tier": product.tier,
                "paypal_subscription_id": subscription_id,
                "expires_at": timezone.now() + timedelta(days=30),
                "cancelled_at": None
            }
        )
        
        # Create order record
        Order.objects.get_or_create(
            paypal_order_id=subscription_id,
            defaults={"user_id": user_id, "status": "completed"}
        )
    
    action = "granted" if created else "updated"
    return Response(
        {"detail": f"Access {action}", "tier": product.tier},
        status=status.HTTP_200_OK
    )


def handle_payment_completed(data):
    """Handle recurring payment completion."""
    import logging
    logger = logging.getLogger(__name__)
    
    resource = data.get("resource", {})
    billing_agreement_id = resource.get("billing_agreement_id")
    
    if not billing_agreement_id:
        return Response(
            {"detail": "Missing billing_agreement_id"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Find user access by PayPal subscription ID
    try:
        access = UserAdvanceAccess.objects.get(paypal_subscription_id=billing_agreement_id)
        
        # Get updated subscription details from PayPal to get next billing time
        paypal_service = PayPalService()
        result = paypal_service.get_subscription_details(billing_agreement_id)
        
        if result['success']:
            subscription = result['subscription']
            billing_info = subscription.get('billing_info', {})
            next_billing_time = billing_info.get('next_billing_time')
            
            if next_billing_time:
                from dateutil import parser
                access.expires_at = parser.isoparse(next_billing_time)
            else:
                # Fallback to 30 days
                access.expires_at = timezone.now() + timedelta(days=30)
        else:
            # If we can't get subscription details, use fallback
            access.expires_at = timezone.now() + timedelta(days=30)
        
        access.save()
        
        return Response(
            {"detail": "Subscription renewed"},
            status=status.HTTP_200_OK
        )
    except UserAdvanceAccess.DoesNotExist:
        return Response(
            {"detail": "Subscription not found"},
            status=status.HTTP_404_NOT_FOUND
        )


def handle_subscription_cancelled(data):
    """Handle subscription cancellation."""
    resource = data.get("resource", {})
    subscription_id = resource.get("id")
    
    if not subscription_id:
        return Response(
            {"detail": "Missing subscription_id"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        access = UserAdvanceAccess.objects.get(paypal_subscription_id=subscription_id)
        access.cancelled_at = timezone.now()
        # Keep expires_at as is - user retains access until expiry
        access.save()
        
        return Response(
            {"detail": "Subscription marked as cancelled"},
            status=status.HTTP_200_OK
        )
    except UserAdvanceAccess.DoesNotExist:
        return Response(
            {"detail": "Subscription not found"},
            status=status.HTTP_404_NOT_FOUND
        )


def handle_subscription_suspended(data):
    """Handle subscription suspension (e.g., payment failure)."""
    return handle_subscription_cancelled(data)


def handle_subscription_expired(data):
    """Handle subscription expiration."""
    resource = data.get("resource", {})
    subscription_id = resource.get("id")
    
    if not subscription_id:
        return Response(
            {"detail": "Missing subscription_id"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        access = UserAdvanceAccess.objects.get(paypal_subscription_id=subscription_id)
        # Mark as expired by setting both cancelled and expires to now
        access.cancelled_at = timezone.now()
        access.expires_at = timezone.now()
        access.save()
        
        return Response(
            {"detail": "Subscription expired"},
            status=status.HTTP_200_OK
        )
    except UserAdvanceAccess.DoesNotExist:
        return Response(
            {"detail": "Subscription not found"},
            status=status.HTTP_404_NOT_FOUND
        )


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
def activate_subscription(request):
    """
    Activate a subscription immediately after PayPal approval.
    This is called from the frontend after successful PayPal checkout.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    subscription_id = request.data.get('subscription_id')
    product_id = request.data.get('product_id')
    
    if not subscription_id or not product_id:
        return Response(
            {"detail": "subscription_id and product_id are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        product = Product.objects.get(pk=product_id, is_active=True)
    except Product.DoesNotExist:
        return Response(
            {"detail": "Product not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Verify subscription with PayPal
    try:
        paypal_service = PayPalService()
        result = paypal_service.get_subscription_details(subscription_id)
        
        if not result['success']:
            error_msg = result.get('error')
            return Response(
                {"detail": f"Failed to verify subscription: {error_msg}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        subscription = result['subscription']
        
        # Check if subscription is active or approved
        sub_status = subscription.get('status', '')
        
        if sub_status not in ['ACTIVE', 'APPROVED']:
            return Response(
                {"detail": f"Subscription is not active (status: {sub_status})"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get next billing time from PayPal subscription
        billing_info = subscription.get('billing_info', {})
        next_billing_time = billing_info.get('next_billing_time')
        
        if next_billing_time:
            from dateutil import parser
            expires_at = parser.isoparse(next_billing_time)
        else:
            # Fallback to 30 days if billing info not available
            expires_at = timezone.now() + timedelta(days=30)
        
    except Exception as e:
        return Response(
            {"detail": f"Error verifying subscription: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    # Grant access
    try:
        with transaction.atomic():
            access, created = UserAdvanceAccess.objects.update_or_create(
                user=request.user,
                defaults={
                    "tier": product.tier,
                    "paypal_subscription_id": subscription_id,
                    "expires_at": expires_at,
                    "cancelled_at": None
                }
            )
            
            # Create order record
            Order.objects.get_or_create(
                paypal_order_id=subscription_id,
                defaults={"user": request.user, "status": "completed"}
            )
        
        action = "granted" if created else "updated"
        
        return Response(
            {
                "detail": f"Access {action}",
                "tier": product.tier,
                "tier_display": access.get_tier_display(),
                "expires_at": access.expires_at
            },
            status=status.HTTP_200_OK
        )
    except Exception as e:
        return Response(
            {"detail": f"Error granting access: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def cancel_subscription(request):
    """
    Cancel the user's subscription.
    Access remains active until the original 30-day period expires.
    Also cancels the PayPal subscription if it exists.
    """
    try:
        access = UserAdvanceAccess.objects.get(user=request.user)
        
        if access.cancelled_at:
            return Response(
                {"detail": "Subscription is already cancelled", "expires_at": access.expires_at},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Cancel PayPal subscription if it exists
        if access.paypal_subscription_id:
            paypal_service = PayPalService()
            result = paypal_service.cancel_subscription(access.paypal_subscription_id)
            if not result['success']:
                return Response(
                    {"detail": f"Failed to cancel PayPal subscription: {result.get('error')}"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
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
