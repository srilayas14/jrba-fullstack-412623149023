# BUGS.md

## Bug 1: Quote API Validation
**Problem:** The quote request returned a validation error.

**Fix:** Updated the API request parameters to match the server endpoint.

## Bug 2: Incorrect Total Display
**Problem:** The browser displayed ?NaN.

**Fix:** Updated the JavaScript to read the correct subtotal, GST and total fields.

## Bug 3: Peak Hour Calculation
**Problem:** 18:00 was not treated as a peak hour.

**Fix:** Changed the condition to include 18:00.

## Bug 4: Last Booking Slot
**Problem:** A booking starting at 21:00 for one hour was rejected.

**Fix:** Corrected the closing-time validation.

## Bug 5: GST Rounding
**Problem:** GST was rounded incorrectly.

**Fix:** Used half-up rounding instead of Python's default rounding.

## Bug 6: Date Display
**Problem:** The browser could show the previous date after midnight.

**Fix:** Updated the date calculation to use the Asia/Kolkata timezone.
