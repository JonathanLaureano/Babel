"""
PayPal service for handling subscriptions, orders, and webhooks.
"""
from django.conf import settings
import json

try:
    from paypalserversdk.http.auth.o_auth_2 import ClientCredentialsAuthCredentials
    from paypalserversdk.paypal_serversdk_client import PaypalServersdkClient, Environment
    from paypalserversdk.controllers.orders_controller import OrdersController
    from paypalserversdk.controllers.subscriptions_controller import SubscriptionsController
    from paypalserversdk.models.order_request import OrderRequest
    from paypalserversdk.models.checkout_payment_intent import CheckoutPaymentIntent
    from paypalserversdk.models.amount_with_breakdown import AmountWithBreakdown
    from paypalserversdk.models.purchase_unit_request import PurchaseUnitRequest
    from paypalserversdk.api_helper import ApiHelper
    PAYPAL_SDK_AVAILABLE = True
except ImportError:
    # Handle case where PayPal SDK is not installed
    PAYPAL_SDK_AVAILABLE = False
    ApiHelper = None


class PayPalService:
    """Service for interacting with PayPal API."""
    
    def __init__(self):
        """Initialize PayPal client with credentials from settings."""
        # Configure OAuth 2 Client Credentials
        o_auth_2_client_credentials_auth = ClientCredentialsAuthCredentials(
            o_auth_client_id=settings.PAYPAL_CLIENT_ID,
            o_auth_client_secret=settings.PAYPAL_CLIENT_SECRET
        )
        
        # Determine environment from settings
        environment = Environment.SANDBOX if settings.PAYPAL_MODE.lower() == 'sandbox' else Environment.PRODUCTION
        
        # Initialize client
        self.client = PaypalServersdkClient(
            client_credentials_auth_credentials=o_auth_2_client_credentials_auth,
            environment=environment
        )
        
        self.orders_controller: OrdersController = self.client.orders
        self.subscriptions_controller: SubscriptionsController = self.client.subscriptions
    
    def _get_access_token(self):
        """Get OAuth access token from PayPal."""
        import requests
        import base64
        
        auth_string = f"{settings.PAYPAL_CLIENT_ID}:{settings.PAYPAL_CLIENT_SECRET}"
        auth_bytes = auth_string.encode('ascii')
        base64_auth = base64.b64encode(auth_bytes).decode('ascii')
        
        url = 'https://api-m.sandbox.paypal.com/v1/oauth2/token' if settings.PAYPAL_MODE.lower() == 'sandbox' else 'https://api-m.paypal.com/v1/oauth2/token'
        
        headers = {
            'Authorization': f'Basic {base64_auth}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        data = {'grant_type': 'client_credentials'}
        
        response = requests.post(url, headers=headers, data=data)
        return response.json()['access_token']
    
    def create_subscription_order(self, plan_id: str, user_id: int, product_id: int, return_url: str, cancel_url: str):
        """
        Create a PayPal subscription for a given plan.
        
        Args:
            plan_id: PayPal subscription plan ID
            user_id: User ID for tracking
            product_id: Product ID for tracking
            return_url: URL to redirect after approval
            cancel_url: URL to redirect on cancellation
            
        Returns:
            dict: Response containing subscription details including approval URL
        """
        try:
            collect = {
                'plan_id': plan_id,
                'custom_id': f"{user_id}:{product_id}",  # Track user and product
                'application_context': {
                    'brand_name': 'Babel Library',
                    'user_action': 'SUBSCRIBE_NOW',
                    'return_url': return_url,
                    'cancel_url': cancel_url,
                    'shipping_preference': 'NO_SHIPPING'
                }
            }
            
            result = self.subscriptions_controller.create_subscription(collect)
            
            if result.status_code == 201:
                # result.body is already a Subscription object - convert to dict
                subscription_dict = json.loads(json.dumps(result.body, default=lambda o: o.__dict__))
                return {
                    'success': True,
                    'subscription_id': subscription_dict.get('id'),
                    'status': subscription_dict.get('status'),
                    'links': subscription_dict.get('links', [])
                }
            else:
                return {
                    'success': False,
                    'error': f"Failed to create subscription: {result.status_code}"
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_subscription_details(self, subscription_id: str):
        """
        Get details of a PayPal subscription.
        
        Args:
            subscription_id: PayPal subscription ID
            
        Returns:
            dict: Subscription details
        """
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            result = self.subscriptions_controller.get_subscription({'id': subscription_id})
            
            if result.status_code == 200:
                # The SDK's Subscription model doesn't include 'status' field
                # We need to access the raw response text and parse it
                import json as json_lib
                
                # Get raw response if available
                if hasattr(result, 'raw_body'):
                    subscription_dict = json_lib.loads(result.raw_body)
                elif hasattr(result, 'text'):
                    subscription_dict = json_lib.loads(result.text)
                else:
                    # Fallback: make a direct HTTP request
                    import requests
                    access_token = self._get_access_token()
                    headers = {
                        'Authorization': f'Bearer {access_token}',
                        'Content-Type': 'application/json'
                    }
                    base_url = 'https://api-m.sandbox.paypal.com' if self.client.environment == 'sandbox' else 'https://api-m.paypal.com'
                    response = requests.get(f'{base_url}/v1/billing/subscriptions/{subscription_id}', headers=headers)
                    subscription_dict = response.json()
                
                return {
                    'success': True,
                    'subscription': subscription_dict
                }
            else:
                error_body = result.body if hasattr(result, 'body') else 'No body'
                return {
                    'success': False,
                    'error': f"Failed to get subscription: {result.status_code} - {error_body}"
                }
                
        except Exception as e:
            # Handle all PayPal API errors and exceptions
            error_msg = str(e)
            # Try to extract status code if available
            if hasattr(e, 'response_code'):
                error_msg = f"PayPal API error ({e.response_code}): {error_msg}"
            elif hasattr(e, 'status_code'):
                error_msg = f"PayPal API error ({e.status_code}): {error_msg}"
            return {
                'success': False,
                'error': error_msg
            }
    
    def cancel_subscription(self, subscription_id: str, reason: str = "User requested cancellation"):
        """
        Cancel a PayPal subscription.
        
        Args:
            subscription_id: PayPal subscription ID
            reason: Reason for cancellation
            
        Returns:
            dict: Response indicating success or failure
        """
        try:
            collect = {
                'reason': reason
            }
            
            result = self.subscriptions_controller.cancel_subscription({
                'id': subscription_id,
                'reason': collect['reason']
            })
            
            if result.status_code == 204:
                return {
                    'success': True,
                    'message': 'Subscription cancelled successfully'
                }
            else:
                return {
                    'success': False,
                    'error': f"Failed to cancel subscription: {result.status_code}"
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def verify_webhook_signature(self, headers: dict, body: str):
        """
        Verify PayPal webhook signature for security.
        
        Args:
            headers: Request headers containing webhook signature
            body: Raw request body
            
        Returns:
            bool: True if signature is valid
        """
        # PayPal webhook verification
        # In production, implement proper webhook signature verification
        # https://developer.paypal.com/api/rest/webhooks/rest/#verify-webhook-signature
        
        # For now, return True for development
        # TODO: Implement proper webhook verification in production
        return True
    
    def create_one_time_order(self, amount_cents: int, currency: str, user_id: int, product_id: int):
        """
        Create a one-time payment order (for non-subscription purchases).
        
        Args:
            amount_cents: Amount in cents
            currency: Currency code (e.g., 'USD')
            user_id: User ID for tracking
            product_id: Product ID for tracking
            
        Returns:
            dict: Response containing order details
        """
        try:
            amount_value = f"{amount_cents / 100:.2f}"
            
            order_request = OrderRequest(
                intent=CheckoutPaymentIntent.CAPTURE,
                purchase_units=[
                    PurchaseUnitRequest(
                        amount=AmountWithBreakdown(
                            currency_code=currency,
                            value=amount_value
                        ),
                        custom_id=f"{user_id}:{product_id}"
                    )
                ]
            )
            
            collect = {'body': order_request}
            result = self.orders_controller.create_order(collect)
            
            if result.status_code == 201:
                # result.body is already an Order object - convert to dict
                order_dict = json.loads(json.dumps(result.body, default=lambda o: o.__dict__))
                return {
                    'success': True,
                    'order_id': order_dict.get('id'),
                    'status': order_dict.get('status'),
                    'links': order_dict.get('links', [])
                }
            else:
                return {
                    'success': False,
                    'error': f"Failed to create order: {result.status_code}"
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def capture_order(self, order_id: str):
        """
        Capture payment for an order.
        
        Args:
            order_id: PayPal order ID
            
        Returns:
            dict: Response containing capture details
        """
        try:
            result = self.orders_controller.capture_order({'id': order_id})
            
            if result.status_code == 201:
                # result.body is already a capture object - convert to dict
                capture_dict = json.loads(json.dumps(result.body, default=lambda o: o.__dict__))
                return {
                    'success': True,
                    'capture': capture_dict
                }
            else:
                return {
                    'success': False,
                    'error': f"Failed to capture order: {result.status_code}"
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
