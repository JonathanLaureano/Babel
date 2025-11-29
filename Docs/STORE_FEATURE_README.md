# Store Feature Implementation

## Overview
This implementation adds a subscription-based chapter access system to Babel. Users can purchase access to advanced chapters (chapters beyond #50) for series with 51+ chapters.

## Backend Changes

### Store App (`Backend/babelLibrary/store/`)

**Models** (`models.py`):
- `ChapterAdvanceTier`: Three tier choices (5, 15, 50 chapters)
- `Product`: Store products for each tier
- `Order` & `OrderItem`: Track PayPal orders (for future integration)
- `UserAdvanceAccess`: Tracks which tiers each user has access to

**Views** (`views.py`):
- `ProductViewSet`: List available products
- `my_access`: Get user's current access tiers
- `simulate_purchase`: Test endpoint to grant access without PayPal
- `paypal_webhook`: Webhook handler for future PayPal integration

**URLs** (`urls.py`):
- `/store/products/` - List products
- `/store/me/access` - Get user access
- `/store/simulate-purchase` - Test purchase (POST)
- `/store/paypal/webhook/` - PayPal webhook

### Library App (`Backend/babelLibrary/library/`)

**Views** (`views.py`):
Added utility functions:
- `get_user_max_advance_chapters(user)`: Get highest tier a user has
- `is_chapter_advanced(series, chapter_number)`: Check if chapter is advanced (>50)
- `can_user_access_chapter(user, series, chapter_number)`: Check if user can access a chapter

**Serializers** (`serializers.py`):
Updated `ChapterSerializer` and `ChapterListSerializer`:
- Added `is_advanced` field
- Added `has_access` field
- Truncates content to first 200 words if user doesn't have access

## Frontend Changes

### New Components

**Store Component** (`Frontend/babelUI/src/app/components/Store/store/`):
- Displays login prompt for non-authenticated users
- Shows three subscription tiers (5, 15, 50 chapters)
- Purchase button (currently simulated, PayPal integration pending)
- Shows user's current access tiers

**Store Service** (`Frontend/babelUI/src/app/services/store.service.ts`):
- `getProducts()`: Fetch available products
- `getMyAccess()`: Get user's access tiers
- `simulatePurchase(tier)`: Simulate a purchase for testing

### Updated Components

**Navbar** (`navbar.html`):
- Added "Store" link in navigation

**Series Page** (`series-page/`):
- Chapters show "Advanced" badge if they're advanced chapters
- Locked chapters show 🔒 icon and red border
- Advanced chapters show purple border

**Chapter Page** (`chapter-page/`):
- Shows restricted content notice for locked chapters
- Notice explains preview limitation (200 words)
- Provides link to store to purchase access

**Homepage** (`homepage.ts`):
- Filters recent chapters to only show accessible ones
- Non-authenticated users or users without access only see non-advanced chapters

### Models
**Chapter Interface** (`models/chapter.ts`):
- Added `is_advanced: boolean`
- Added `has_access: boolean`

### Routing
**Routes** (`app.routes.ts`):
- Added `/store` route for the Store component

## How It Works

1. **Advanced Chapters**: 
   - First 100 chapters are ALWAYS free for everyone
   - Series with 100 or fewer chapters: All chapters are free
   - Series with 101+ chapters: Chapters beyond 100 are "advanced"

2. **Access Control**:
   
   **For series with 100 or fewer chapters:**
   - All chapters are free for everyone
   
   **For series with 101-150 chapters:**
   - First 100 chapters: Free for everyone
   - Remaining chapters: Advanced (require subscription)
   - Examples:
     - 116-chapter series (16 advanced chapters available):
       - Free for all: Chapters 1-100
       - 5-chapter tier: Chapters 1-105
       - 15-chapter tier: Chapters 1-115
       - 50-chapter tier: Chapters 1-116 (only 16 advanced available)
     - 137-chapter series (37 advanced chapters available):
       - Free for all: Chapters 1-100
       - 5-chapter tier: Chapters 1-105
       - 15-chapter tier: Chapters 1-115
       - 50-chapter tier: Chapters 1-137 (only 37 advanced available)
   
   **For series with 151+ chapters:**
   - First X chapters: Free (X = total - 50)
   - Last 50 chapters: Advanced
   - Examples:
     - 200-chapter series:
       - Free for all: Chapters 1-150 (200 - 50)
       - 5-chapter tier: Chapters 1-155
       - 15-chapter tier: Chapters 1-165
       - 50-chapter tier: Chapters 1-200
   
   As new chapters are added:
   - For 101-150 chapter series: Advanced pool grows until it reaches 50
   - For 151+ chapter series: Free range expands, last 50 remain advanced

3. **Content Restriction**:
   - If user cannot access an advanced chapter, only the first 200 words are shown
   - A prominent notice appears explaining the limitation

4. **Purchase Flow** (Current - Test Mode):
   - User logs in
   - Goes to `/store`
   - Clicks "Purchase (Test)" button for desired tier
   - Access is immediately granted via `simulate_purchase` endpoint

5. **Purchase Flow** (Future - PayPal):
   - User will be redirected to PayPal
   - After payment, webhook will grant access
   - `paypal_webhook` endpoint already exists and ready

## Testing

To test the feature:

1. Create a series with 51+ chapters
2. Log in as a user
3. Navigate to the Store page
4. Click "Purchase (Test)" on any tier
5. Navigate to the series and verify:
   - Advanced chapters show the badge
   - You can access chapters based on your tier
6. Try accessing a locked chapter - it should show only 200 words
7. Log out and verify non-advanced chapters are still accessible

## Database

**Migrations**:
- `store/0001_initial.py`: Initial store models
- `store/0002_add_sample_products.py`: Populates store with 3 products ($5, $12, $30)

**Sample Products Created**:
1. 5 Chapters - $5.00
2. 15 Chapters - $12.00
3. 50 Chapters - $30.00

## Future Enhancements

1. **PayPal Integration**: Replace simulate_purchase with actual PayPal buttons
2. **Subscription Management**: Allow users to manage/cancel subscriptions
3. **Time-based Access**: Add expiration dates to subscriptions
4. **Preview Length**: Make the 200-word preview configurable
5. **Series-specific Subscriptions**: Allow per-series subscriptions instead of global

## Notes

- The current implementation uses a "test purchase" system - no actual payments are processed
- The PayPal webhook is implemented but not yet connected to PayPal buttons
- All advanced chapter logic is server-side to prevent unauthorized access
- Frontend properly respects `is_advanced` and `has_access` flags from the API
