# Troubleshooting Guide

## Common Issues and Solutions

### 1. TargetClosedError: Target page, context or browser has been closed

#### **Symptoms**
```
playwright._impl._errors.TargetClosedError: Target page, context or browser has been closed
```

#### **Root Cause**
When Playwright's `page.goto()` fails with certain errors (like navigation issues, SSL errors, or bot detection), it internally closes the page/browser. If your code tries to retry navigation using the same page object, it fails with `TargetClosedError`.

#### **Why It Happened**
1. First navigation attempt fails (e.g., site blocks automated browsers)
2. Playwright closes the page/browser internally
3. Code tries to use the closed page for a retry → Error

#### **Solution Implemented**
- **Detect terminal errors**: Don't retry on `TargetClosedError` or `PlaywrightError`
- **Smart retry logic**: Only retry on timeout errors
- **Better error handling**: Distinguish between recoverable and terminal errors

#### **Code Changes**
```python
try:
    response = await page.goto(url, wait_until="networkidle")
except (TargetClosedError, PlaywrightError) as nav_error:
    # Terminal error - don't retry
    return error_response
except PlaywrightTimeoutError as timeout_error:
    # Timeout - safe to retry with different strategy
    response = await page.goto(url, wait_until="domcontentloaded")
```

---

### 2. Websites Blocking Automated Access

#### **Symptoms**
- Navigation fails immediately
- "Access Denied" or "403 Forbidden" errors
- Page loads but content is blocked

#### **Root Cause**
Many websites detect and block automated browsers (Playwright, Selenium, etc.) to prevent scraping.

#### **Solution Implemented**
1. **Realistic User Agent**: Mimics Chrome browser
2. **Anti-Detection Args**: Disable automation flags
3. **Proper Viewport**: Standard 1920x1080 resolution

```python
browser = await p.chromium.launch(
    headless=settings.PLAYWRIGHT_HEADLESS,
    args=[
        '--disable-blink-features=AutomationControlled',
        '--disable-dev-shm-usage',
        '--no-sandbox'
    ]
)

page = await browser.new_page(
    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ...',
    viewport={'width': 1920, 'height': 1080}
)
```

#### **Additional Tips**
- Some sites still detect automation - this is expected
- Consider adding delays between requests
- Respect `robots.txt` and rate limits

---

### 3. Timeout Errors

#### **Symptoms**
```
TimeoutError: Timeout 30000ms exceeded
```

#### **Root Cause**
Page takes longer than configured timeout to load.

#### **Solutions**

**Option 1: Increase Timeout (in `.env`)**
```env
PLAYWRIGHT_TIMEOUT=60000  # 60 seconds
```

**Option 2: Use Less Strict Wait Strategy**
The service now automatically falls back:
- First tries `networkidle` (waits for network to be idle)
- Falls back to `domcontentloaded` (waits only for DOM)

---

### 4. Memory Leaks / High Resource Usage

#### **Symptoms**
- Server memory usage grows over time
- Slow responses after many requests

#### **Root Cause**
Browser instances not being cleaned up properly.

#### **Solution Implemented**
Using `async with async_playwright()` context manager ensures automatic cleanup:
```python
async with async_playwright() as p:
    browser = await p.chromium.launch(...)
    # ... do work ...
    # Browser automatically closed when exiting context
```

**No manual cleanup needed** - context manager handles it.

---

### 5. SSL/Certificate Errors

#### **Symptoms**
```
SSL: CERTIFICATE_VERIFY_FAILED
```

#### **Solution**
Add to browser launch args (for testing only):
```python
browser = await p.chromium.launch(
    args=['--ignore-certificate-errors']
)
```

⚠️ **Warning**: Only use in development/testing environments.

---

### 6. Logs Too Verbose

#### **Symptoms**
Too many log messages cluttering output.

#### **Solution**
Adjust log level in `.env`:
```env
LOG_LEVEL=WARNING  # Only warnings and errors
# or
LOG_LEVEL=ERROR    # Only errors
```

---

### 7. Can't Parse Specific Website

#### **Debugging Steps**

1. **Test URL manually** in browser
2. **Check robots.txt**: `https://example.com/robots.txt`
3. **Try different wait strategies**:
   ```python
   # In code, you can test:
   await page.goto(url, wait_until="load")  # Less strict
   await page.goto(url, wait_until="domcontentloaded")
   await page.goto(url, wait_until="networkidle")  # Most strict
   ```

4. **Check if site requires JavaScript**:
   ```python
   await page.wait_for_load_state("networkidle")
   await page.wait_for_timeout(2000)  # Extra wait
   ```

5. **Enable non-headless mode** (in `.env`):
   ```env
   PLAYWRIGHT_HEADLESS=false
   ```
   Watch what happens in the actual browser.

---

## Error Response Format

When Playwright agent encounters an error, it returns:

```json
{
  "url": "https://example.com",
  "success": false,
  "documents": [],
  "total_documents": 0,
  "error": "Failed to navigate to URL: TargetClosedError...",
  "metadata": {}
}
```

This is **not a failure** - it's a graceful error response. The HTTP status is still 200.

---

## Logging for Debugging

### Enable DEBUG logs

In `.env`:
```env
LOG_LEVEL=DEBUG
```

### What DEBUG logs show:
- Each document link found
- Detailed navigation steps
- Browser configuration
- Timing information

### Example DEBUG output:
```
2025-10-18 08:07:45 - agents.playwright_agent.service - DEBUG - Document link found
  url: https://example.com/doc.pdf
  type: pdf
  filename: doc.pdf
```

---

## Performance Tuning

### Reduce Timeout for Faster Failures
```env
PLAYWRIGHT_TIMEOUT=15000  # 15 seconds
```

### Adjust Wait Strategy
Edit `service.py` to change default:
```python
# More lenient - faster but might miss dynamic content
response = await page.goto(url, wait_until="domcontentloaded")

# More strict - slower but captures everything
response = await page.goto(url, wait_until="networkidle")
```

---

## When to Contact Support

If you see:
- Consistent crashes (not graceful errors)
- Memory leaks that persist after fixes
- Browser won't launch at all
- Playwright installation issues

Check:
1. Playwright browsers installed: `playwright install chromium`
2. System dependencies: `playwright install-deps chromium`
3. Sufficient memory/disk space
4. Python version compatibility (3.8+)

---

## Quick Diagnostic Commands

```bash
# Test Playwright installation
python3 -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); print('OK')"

# Check browser installation
playwright show-trace

# Verify Python packages
pip list | grep playwright

# Test with simple URL
curl -X POST http://localhost:8000/api/playwright_agent \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

---

## Summary

The `TargetClosedError` has been **fixed** by:
1. ✅ Detecting terminal errors and not retrying
2. ✅ Only retrying on timeout errors
3. ✅ Adding browser anti-detection features
4. ✅ Comprehensive error logging

The service now handles failures gracefully and provides detailed error information for debugging.
