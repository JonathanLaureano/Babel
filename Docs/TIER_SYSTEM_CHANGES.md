# Tier System Changes - Single Tier Per User

## Overview
Updated the tier system to enforce that users can only have **one active tier at a time**. Higher tiers automatically grant access to all lower tier benefits, and users can upgrade or downgrade by changing their tier.

## Key Changes

### 1. Database Model (`store/models.py`)
- **UserAdvanceAccess Model**:
  - Changed `user` field from `ForeignKey` to `OneToOneField` with `primary_key=True`
  - Removed the old `id` field
  - Removed `unique_together = ("user", "tier")` constraint
  - Added `updated_at` field to track tier changes
  - Added helper methods:
    - `has_access_to(required_tier)` - Check if user's tier grants access to a required tier
    - `can_upgrade_to(new_tier)` - Check if a new tier is an upgrade

- **ChapterAdvanceTier**:
  - Added class methods for tier comparison:
    - `get_tier_value(tier)` - Returns numeric value (5, 15, or 50)
    - `is_higher_tier(tier1, tier2)` - Compare two tiers
    - `has_access_to_tier(user_tier, required_tier)` - Check if user tier grants access

### 2. API Endpoints (`store/views.py`)

#### `paypal_webhook` (POST)
- Updated to use `update_or_create` instead of `get_or_create`
- Automatically replaces existing tier with new tier (upgrade/downgrade)
- Returns "upgraded" or "granted" based on whether tier existed

#### `my_access` (GET)
- Returns user's current tier plus all accessible lower tiers (for UI display)
- Returns:
  ```json
  {
    "tier": "15",
    "tiers": ["5", "15"],
    "tier_display": "15 chapters ahead",
    "granted_at": "2025-11-26T...",
    "updated_at": "2025-11-26T...",
    "expires_at": "2025-12-26T...",
    "cancelled_at": null,
    "is_cancelled": false
  }
  ```
- The `tiers` array includes all tiers the user has access to (current tier and all lower tiers)
- For tier 50: `tiers: ["5", "15", "50"]`
- For tier 15: `tiers: ["5", "15"]`
- For tier 5: `tiers: ["5"]`
- Returns `{"tier": null, "tiers": [], "tier_display": null}` if user has no tier
- If subscription expired: returns `{"tier": null, "tiers": [], "expired": true, "expired_at": "..."}`

#### `simulate_purchase` (POST)
- Enhanced to detect upgrade/downgrade/unchanged scenarios
- Updates existing tier instead of creating duplicate
- Returns action type: "granted", "upgraded", "downgraded", or "unchanged"

### 3. View Helpers (`library/views.py`)

#### `get_user_max_advance_chapters(user)`
- Updated to query single tier using `UserAdvanceAccess.objects.get(user=user)`
- Returns 0 if user has no tier (DoesNotExist)

### 4. Serializers

#### `CreateTranslationJobSerializer` (`translator/serializers.py`)
- Updated to use single tier lookup
- Uses `UserAdvanceAccess.objects.get(user=request.user)` instead of filtering

### 5. Migration (`store/migrations/0003_convert_to_single_tier.py`)

The migration handles:
1. **Data consolidation**: If a user has multiple tiers, keeps only the highest tier
2. **Schema changes**:
   - Removes `unique_together` constraint
   - Adds `updated_at` field
   - Removes old `id` primary key
   - Converts `user` field to `OneToOneField` with `primary_key=True`
   - Sets explicit table name

## Tier Hierarchy

The system now follows this hierarchy:
- **Tier 50**: Has access to 5, 15, and 50 chapter tiers
- **Tier 15**: Has access to 5 and 15 chapter tiers
- **Tier 5**: Has access to 5 chapter tier only

## Usage Examples

### Check User's Tier
```python
from store.models import UserAdvanceAccess

try:
    access = UserAdvanceAccess.objects.get(user=user)
    print(f"User has tier: {access.tier}")
    print(f"Display: {access.get_tier_display()}")
except UserAdvanceAccess.DoesNotExist:
    print("User has no tier")
```

### Check Access to Specific Tier
```python
from store.models import ChapterAdvanceTier

# Check if user's tier grants access to tier 15
if access.has_access_to(ChapterAdvanceTier.FIFTEEN):
    print("User can access tier 15 content")
```

### Upgrade User's Tier
```python
# Simple upgrade - just update the tier field
access.tier = ChapterAdvanceTier.FIFTY
access.save()
```

### Create or Update Tier
```python
# This will create or update in one operation
access, created = UserAdvanceAccess.objects.update_or_create(
    user=user,
    defaults={'tier': ChapterAdvanceTier.FIFTEEN}
)
```

## Benefits

1. **Simplified Logic**: No need to check multiple tier records
2. **Clear Hierarchy**: Higher tiers automatically include lower tier access
3. **Easier Upgrades**: Just update the tier field, no need to manage multiple records
4. **Database Integrity**: OneToOneField enforces single tier at database level
5. **Better UX**: Users clearly see their single active tier

## Breaking Changes

⚠️ **Frontend Interface**:
- The `my_access` endpoint returns both:
  - `tier`: The user's single purchased tier (e.g., `"15"`)
  - `tiers`: Array of all accessible tiers including lower tiers (e.g., `["5", "15"]`)
- The `tiers` array is for UI convenience (e.g., showing badges for all accessible tiers)
- Subscription management fields: `expires_at`, `cancelled_at`, `is_cancelled`

## Testing

All core functionality tested and verified:
- ✅ Single tier enforcement (database constraint)
- ✅ Tier hierarchy (higher tiers grant lower access)
- ✅ Tier comparison methods
- ✅ Upgrade/downgrade detection
- ✅ Chapter access control based on tiers
- ✅ User without tier defaults to 0 advance chapters
