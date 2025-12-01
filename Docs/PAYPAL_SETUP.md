# PayPal Subscription Integration

## Overview
PayPal subscription integration has been successfully added to the Babel Library application. Users can now purchase subscription tiers through PayPal, which grants them access to advanced chapters.

## What Was Implemented

### Backend (Django)

1. **PayPal Service** (`store/paypal_service.py`)
   - Handles PayPal API interactions
   - Creates subscriptions
   - Manages subscription cancellations
   - Processes webhooks

2. **Model Updates** (`store/models.py`)
   - Added `paypal_plan_id` field to `Product` model
   - Added `paypal_subscription_id` field to `UserAdvanceAccess` model

3. **New API Endpoints**
   - `POST /api/store/paypal/create-subscription/` - Creates PayPal subscription
   - `POST /api/store/paypal/webhook/` - Handles PayPal webhooks
   - Updated `POST /api/store/me/cancel` - Now cancels PayPal subscriptions

4. **Settings Configuration** (`settings.py`)
   - `PAYPAL_CLIENT_ID` - Your PayPal client ID
   - `PAYPAL_CLIENT_SECRET` - Your PayPal client secret
   - `PAYPAL_MODE` - 'sandbox' or 'production'

### Frontend (Angular)

1. **New PayPal Checkout Component** (`components/Admin/paypal-checkout/`)
   - Dedicated checkout page with PayPal buttons
   - Product summary display
   - Handles subscription approval and cancellation
   - Route: `/checkout/:id`

2. **Updated Store Component**
   - Added "Subscribe with PayPal" buttons
   - Navigation to checkout page
   - Success message display after purchase
   - Differentiates between PayPal and test purchases

3. **Service Updates** (`services/store.service.ts`)
   - Added `createPayPalSubscription()` method
   - Updated `Product` interface with `paypal_plan_id`

4. **PayPal SDK Integration**
   - Added PayPal JavaScript SDK to `index.html`
   - Configured for subscription payments

## Setup Instructions

### 1. Configure PayPal Plans
Before using the integration, you need to add your PayPal Subscription Plan IDs to each product:

```python
# In Django admin or shell
from store.models import Product

# Update each product with its corresponding PayPal plan ID
product_5_chapters = Product.objects.get(tier='5')
product_5_chapters.paypal_plan_id = 'P-XXXXXXXXXXXXX'  # Your 5-chapter plan ID
product_5_chapters.save()

product_15_chapters = Product.objects.get(tier='15')
product_15_chapters.paypal_plan_id = 'P-XXXXXXXXXXXXX'  # Your 15-chapter plan ID
product_15_chapters.save()

product_50_chapters = Product.objects.get(tier='50')
product_50_chapters.paypal_plan_id = 'P-XXXXXXXXXXXXX'  # Your 50-chapter plan ID
product_50_chapters.save()
```

### 2. Environment Variables
Ensure these are set in your `.env` file:

```bash
# PayPal Configuration
PAYPAL_CLIENT_ID=your-client-id-here
PAYPAL_CLIENT_SECRET=your-client-secret-here
PAYPAL_MODE=sandbox  # or 'production'
```

### 3. Configure PayPal Webhooks
Set up webhooks in your PayPal Developer Dashboard to point to:
```
https://yourdomain.com/api/store/paypal/webhook/
```

Subscribe to these events:
- `BILLING.SUBSCRIPTION.ACTIVATED`
- `PAYMENT.SALE.COMPLETED`
- `BILLING.SUBSCRIPTION.CANCELLED`
- `BILLING.SUBSCRIPTION.SUSPENDED`
- `BILLING.SUBSCRIPTION.EXPIRED`

### 4. Update Frontend URLs
If deploying to production, update the return/cancel URLs in:
- `paypal-checkout.ts` - Update the redirect URLs in the component

## How It Works

### Purchase Flow
1. User clicks "Subscribe with PayPal" on store page
2. User is redirected to `/checkout/:productId`
3. Checkout page displays product details and PayPal button
4. User clicks PayPal button and completes payment on PayPal's site
5. PayPal redirects back to store with success message
6. Webhook from PayPal activates user's subscription

### Subscription Management
- Subscriptions auto-renew every 30 days
- Users can cancel anytime from the store page
- Access continues until the end of current billing period
- Webhook handles renewal payments and updates expiry dates

### Webhook Events
- **ACTIVATED**: Grants initial access when subscription is created
- **PAYMENT.SALE.COMPLETED**: Extends access by 30 days on renewal
- **CANCELLED**: Marks subscription as cancelled
- **EXPIRED**: Removes access when subscription ends

## Testing

### Sandbox Testing
1. Use PayPal sandbox accounts for testing
2. Create test subscription plans in PayPal sandbox
3. Add sandbox plan IDs to products
4. Test complete purchase flow

### Production Checklist
- [ ] Switch `PAYPAL_MODE` to 'production'
- [ ] Update with production client ID and secret
- [ ] Configure production webhook URL
- [ ] Add production plan IDs to products
- [ ] Test webhook reception
- [ ] Verify subscription creation and cancellation

## Files Modified/Created

### Backend
- Created: `store/paypal_service.py`
- Modified: `store/models.py`
- Modified: `store/views.py`
- Modified: `store/urls.py`
- Modified: `store/serializers.py`
- Modified: `babelLibrary/settings.py`
- Created: `store/migrations/0005_product_paypal_plan_id_and_more.py`

### Frontend
- Created: `components/Admin/paypal-checkout/paypal-checkout.ts`
- Created: `components/Admin/paypal-checkout/paypal-checkout.html`
- Created: `components/Admin/paypal-checkout/paypal-checkout.css`
- Modified: `components/Admin/store/store.ts`
- Modified: `components/Admin/store/store.html`
- Modified: `components/Admin/store/store.css`
- Modified: `services/store.service.ts`
- Modified: `app.routes.ts`
- Modified: `index.html`
- Modified: `environments/environment.ts`

## Dependencies
- Backend: `paypal-server-sdk==1.0.0` (already in requirements.txt)
- Frontend: PayPal JavaScript SDK (loaded via CDN)

## Support
For PayPal API documentation, visit:
- https://developer.paypal.com/docs/subscriptions/
- https://developer.paypal.com/api/rest/
