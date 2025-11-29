# Store Feature Test Scenarios

## Test the Chapter Access Logic

### Scenario 1: Series with 50 chapters
**Expected:** All chapters free for everyone (no advanced chapters)
- Non-authenticated user: Access to chapters 1-50 ✓
- User with no tier: Access to chapters 1-50 ✓
- User with 5-tier: Access to chapters 1-50 ✓
- User with 15-tier: Access to chapters 1-50 ✓
- User with 50-tier: Access to chapters 1-50 ✓

### Scenario 2: Series with 100 chapters
**Expected:** All chapters free for everyone (no advanced chapters)
- Non-authenticated user: Access to chapters 1-100 ✓
- User with no tier: Access to chapters 1-100 ✓
- User with any tier: Access to chapters 1-100 ✓

### Scenario 3: Series with 116 chapters
**Expected:** First 100 free, 16 advanced chapters (101-116)
- Non-authenticated user: Access to chapters 1-100 only
  - Chapter 101: ❌ Shows 200 words + restriction notice
- User with no tier: Access to chapters 1-100 only
  - Chapter 101: ❌ Shows 200 words + restriction notice
- User with 5-tier: Access to chapters 1-105
  - Chapter 105: ✓ Full access
  - Chapter 106: ❌ Shows 200 words + restriction notice
- User with 15-tier: Access to chapters 1-115
  - Chapter 115: ✓ Full access
  - Chapter 116: ❌ Shows 200 words + restriction notice
- User with 50-tier: Access to chapters 1-116 (full access)
  - Chapter 116: ✓ Full access

### Scenario 4: Series with 137 chapters
**Expected:** First 100 free, 37 advanced chapters (101-137)
- Non-authenticated user: Access to chapters 1-100 only
- User with no tier: Access to chapters 1-100 only
- User with 5-tier: Access to chapters 1-105
- User with 15-tier: Access to chapters 1-115
- User with 50-tier: Access to chapters 1-137 (full access, only 37 advanced available)

### Scenario 5: Series with 150 chapters
**Expected:** First 100 free, 50 advanced chapters (101-150)
**This is the transition point**
- Non-authenticated user: Access to chapters 1-100 only
- User with 5-tier: Access to chapters 1-105
- User with 15-tier: Access to chapters 1-115
- User with 50-tier: Access to chapters 1-150 (full access)

### Scenario 6: Series with 151 chapters
**Expected:** First 101 free (151-50=101), last 50 advanced (102-151)
**Now using the "last 50" logic**
- Non-authenticated user: Access to chapters 1-101
  - Chapter 101: ✓ Free
  - Chapter 102: ❌ Advanced
- User with 5-tier: Access to chapters 1-106
- User with 15-tier: Access to chapters 1-116
- User with 50-tier: Access to chapters 1-151 (full access)

### Scenario 7: Series with 200 chapters
**Expected:** First 150 free (200-50=150), last 50 advanced (151-200)
- Non-authenticated user: Access to chapters 1-150
  - Chapter 150: ✓ Free
  - Chapter 151: ❌ Advanced
- User with 5-tier: Access to chapters 1-155
- User with 15-tier: Access to chapters 1-165
- User with 50-tier: Access to chapters 1-200 (full access)

### Scenario 8: Dynamic Growth (116 → 117 chapters)
**Test that adding chapters updates access correctly**

**Before (116 chapters):**
- Free: 1-100
- User with 5-tier: 1-105

**After adding chapter 117:**
- Free: Still 1-100 (series still ≤150)
- User with 5-tier: Still 1-105
- Chapter 117 is locked (would need 17-tier or 50-tier)

### Scenario 9: Dynamic Growth (150 → 151 chapters)
**Test the transition from fixed to dynamic logic**

**Before (150 chapters):**
- Free: 1-100
- Advanced: 101-150 (50 chapters)
- User with 5-tier: 1-105

**After adding chapter 151:**
- Free: 1-101 (151-50=101) ← Free range expanded!
- Advanced: 102-151 (50 chapters)
- User with 5-tier: 1-106 ← Access expanded!

### Scenario 10: Dynamic Growth (200 → 201 chapters)
**Test that free range continues to expand**

**Before (200 chapters):**
- Free: 1-150 (200-50)
- User with 5-tier: 1-155

**After adding chapter 201:**
- Free: 1-151 (201-50) ← Free range expanded!
- User with 5-tier: 1-156 ← Access expanded!

## UI Tests

### Store Page
1. Non-authenticated user sees login prompt
2. Authenticated user sees three tier cards
3. Tier cards show correct pricing ($5, $12, $30)
4. Purchase button says "Purchase (Test)"
5. After purchase, badge shows "✓ You own this tier"
6. "Your Current Access" section shows owned tiers

### Series Page
1. Chapters beyond 100 show "Advanced" badge
2. Locked chapters (beyond user's tier) show 🔒 icon
3. Locked chapters have red left border
4. Advanced chapters (user has access) have purple left border
5. Non-advanced chapters have no special styling

### Chapter Page
1. Accessible chapter shows full content
2. Locked chapter shows only ~200 words
3. Locked chapter shows restriction notice with:
   - Lock icon
   - "This is a preview" message
   - Link to store
   - "Visit Store" button

### Homepage
1. Recent chapters list only shows accessible chapters
2. Non-authenticated users don't see locked chapters in recent list
3. Users with tiers see chapters up to their access level

## Backend API Tests

### `/store/products/`
- Returns 3 products (5, 15, 50 tiers)
- Includes correct descriptions

### `/store/me/access`
- Requires authentication
- Returns user's tier list

### `/store/simulate-purchase`
- Requires authentication
- Accepts tier: "5", "15", or "50"
- Grants access (creates UserAdvanceAccess)
- Returns success message

### `/library/chapters/{id}/`
- Returns `is_advanced` field (boolean)
- Returns `has_access` field (boolean)
- Truncates content if `is_advanced=true` and `has_access=false`
- Content truncated to ~200 words

### `/library/series/{id}/chapters/`
- Returns chapters with `is_advanced` and `has_access` fields
- Fields calculated correctly based on user's tiers
