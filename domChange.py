import time

try:
    import undetected_chromedriver as uc
    Driver = uc.Chrome
except ImportError:
    import sys
    print("\n[!] ERROR: 'undetected_chromedriver' not found.")
    print("[!] Standard selenium is blocked by Google Login ('This browser or app may not be secure').")
    print("[!] Please run this script using your virtual environment where we installed the bypasses:\n")
    print("    ./venv/bin/python domChange.py\n")
    sys.exit(1)

def inject_network_interceptor(driver):
    """
    Injects a JavaScript proxy via Chrome DevTools Protocol (CDP) before the page loads.
    This intercepts fetch and XHR requests, logs their responses, and modifies them.
    """
    interceptor_js = """
    window.myCapturedLogs = [];
    function customLog(msg) {
        window.myCapturedLogs.push(msg);
    }
    
    customLog("[+] Network Interceptor Injected!");

    // Proxy fetch requests
    const originalFetch = window.fetch;
    window.fetch = async function() {
        const url = typeof arguments[0] === 'string' ? arguments[0] : (arguments[0] && arguments[0].url ? arguments[0].url : 'unknown');
        const response = await originalFetch.apply(this, arguments);
        const clonedResponse = response.clone();
        
        try {
            if (url.includes('datacamp.com')) {
                const contentType = response.headers.get('content-type');
                if (contentType && contentType.includes('application/json')) {
                    const bodyText = await clonedResponse.text();
                    
                    // Log the response if it looks like it's related to progress or user profile
                    if (bodyText.includes('paywall') || bodyText.includes('premium') || bodyText.includes('subscription') || url.includes('/api/')) {
                        customLog("[FETCH] URL: " + url + " | RESPONSE_PREVIEW: " + bodyText.substring(0, 300));
                    }
                    
                    // Look for common subscription/paywall flags
                    let newBody = bodyText
                        .replace(/"has_active_subscription":\\s*false/g, '"has_active_subscription":true')
                        .replace(/"is_premium":\\s*false/g, '"is_premium":true')
                        .replace(/"paywall_active":\\s*true/g, '"paywall_active":false')
                        .replace(/"locked":\\s*true/g, '"locked":false')
                        .replace(/"has_access":\\s*false/g, '"has_access":true')
                        // These exact replacements address the content-authorization API limits!
                        .replace(/"access":\\s*"denied"/g, '"access":"granted"')
                        .replace(/"reason":\\s*"insufficient-subscription"/g, '"reason":""')
                        .replace(/"can_practice":\\s*false/g, '"can_practice":true')
                        .replace(/"is_pro":\\s*false/g, '"is_pro":true')
                        .replace(/"limit_reached":\\s*true/g, '"limit_reached":false')
                        .replace(/"daily_limit_reached":\\s*true/g, '"daily_limit_reached":false')
                        .replace(/"premium_only":\\s*true/g, '"premium_only":false');
                        
                    return new Response(newBody, {
                        status: response.status,
                        statusText: response.statusText,
                        headers: response.headers
                    });
                }
            }
        } catch (e) {
            // Ignore errors
        }
        return response;
    };

    // Proxy XMLHttpRequest
    const originalXHROpen = XMLHttpRequest.prototype.open;
    const originalXHRSend = XMLHttpRequest.prototype.send;

    XMLHttpRequest.prototype.open = function(method, url) {
        this._url = url;
        return originalXHROpen.apply(this, arguments);
    };

    XMLHttpRequest.prototype.send = function() {
        this.addEventListener('readystatechange', function() {
            if (this.readyState === 4 && (this.responseType === '' || this.responseType === 'text')) {
                try {
                    if (typeof this._url === 'string' && this._url.includes('datacamp.com') && this.responseText) {
                        let text = this.responseText;
                        
                        if (text.includes('paywall') || text.includes('premium') || text.includes('subscription') || this._url.includes('/api/')) {
                            customLog("[XHR] URL: " + this._url + " | RESPONSE_PREVIEW: " + text.substring(0, 300));
                        }
                        
                        let newBody = text
                            .replace(/"has_active_subscription":\\s*false/g, '"has_active_subscription":true')
                            .replace(/"is_premium":\\s*false/g, '"is_premium":true')
                            .replace(/"paywall_active":\\s*true/g, '"paywall_active":false')
                            .replace(/"locked":\\s*true/g, '"locked":false')
                            .replace(/"has_access":\\s*false/g, '"has_access":true')
                            // These exact replacements address the content-authorization API limits!
                            .replace(/"access":\\s*"denied"/g, '"access":"granted"')
                            .replace(/"reason":\\s*"insufficient-subscription"/g, '"reason":""')
                            .replace(/"can_practice":\\s*false/g, '"can_practice":true')
                            .replace(/"is_pro":\\s*false/g, '"is_pro":true')
                            .replace(/"limit_reached":\\s*true/g, '"limit_reached":false')
                            .replace(/"daily_limit_reached":\\s*true/g, '"daily_limit_reached":false')
                            .replace(/"premium_only":\\s*true/g, '"premium_only":false');
                        
                        Object.defineProperty(this, 'responseText', { writable: true, value: newBody });
                        Object.defineProperty(this, 'response', { writable: true, value: newBody });
                    }
                } catch(e) {}
            }
        });
        return originalXHRSend.apply(this, arguments);
    };
    """
    
    driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
        'source': interceptor_js
    })

def inject_continuous_paywall_remover(driver):
    """
    Injects a MutationObserver using JavaScript as a fallback visual cleanup.
    """
    js_code = """
    if (!document.body) return;

    function removeAnnoyingElements() {
        // 1. Remove specific paywalls
        const paywall = document.querySelector('article.dc-paywall-container');
        if (paywall) {
            paywall.style.setProperty('display', 'none', 'important');
            const dialog = paywall.closest('[role="dialog"]') || paywall.closest('[class*="Modal"]');
            if (dialog) {
                dialog.style.setProperty('display', 'none', 'important');
                dialog.style.setProperty('pointer-events', 'none', 'important');
            }
        }

        const genericPaywalls = document.querySelectorAll('[class*="paywall" i], [class*="Paywall" i], [class*="Modal-overlay" i], [class*="limit-modal" i], [data-testid="modal-overlay"]');
        genericPaywalls.forEach(el => {
            if (el && el.style) {
                el.style.setProperty('display', 'none', 'important');
            }
        });

        // 2. Global Unblocker (body, html, roots)
        const roots = document.querySelectorAll('html, body, #root, #__next, #app, main');
        roots.forEach(el => {
            el.style.setProperty('overflow', 'auto', 'important');
            el.style.setProperty('pointer-events', 'auto', 'important');
            el.style.setProperty('filter', 'none', 'important');
        });

        // 3. Find and disable full-screen blockers (invisible overlays that intercept clicks)
        document.querySelectorAll('div, section').forEach(el => {
            try {
                const style = window.getComputedStyle(el);
                if (style.position === 'fixed' || style.position === 'absolute') {
                    const zIndex = parseInt(style.zIndex);
                    if (zIndex > 10) {
                        const rect = el.getBoundingClientRect();
                        if (rect.width >= window.innerWidth * 0.9 && rect.height >= window.innerHeight * 0.9) {
                            // If it's mostly transparent or has an overlay class, disable pointer events
                            if (el.className.toLowerCase().includes('overlay') || style.backgroundColor.includes('rgba')) {
                                el.style.setProperty('pointer-events', 'none', 'important');
                                el.style.setProperty('display', 'none', 'important');
                            } else {
                                el.style.setProperty('pointer-events', 'none', 'important');
                            }
                        }
                    }
                }
            } catch (e) {}
        });

        // 4. Force enable ALL interactive elements (Practice options are often <li> or <div role="button">)
        document.querySelectorAll('button, li, [role="button"], a, input').forEach(btn => {
            if (btn.disabled) btn.disabled = false;
            btn.classList.remove('disabled');
            btn.removeAttribute('aria-disabled');
            btn.style.setProperty('pointer-events', 'auto', 'important');
            
            // Unlock parents up to 4 levels
            let parent = btn.parentElement;
            for (let i = 0; i < 4; i++) {
                if (parent && parent !== document.body) {
                    try {
                        if (window.getComputedStyle(parent).pointerEvents === 'none') {
                            parent.style.setProperty('pointer-events', 'auto', 'important');
                        }
                    } catch (e) {}
                    parent = parent.parentElement;
                }
            }
        });
    }

    removeAnnoyingElements();

    if (!window.myPaywallObserver) {
        window.myPaywallObserver = new MutationObserver(function(mutations) {
            removeAnnoyingElements();
        });
        window.myPaywallObserver.observe(document.body, { childList: true, subtree: true });
    }
    """
    driver.execute_script(js_code)

if __name__ == "__main__":
    print("Starting browser with anti-bot measures...")
    options = uc.ChromeOptions()
    options.add_argument('--window-size=1920,1080')
    
    # Save session data so you don't have to log in every time!
    import os
    profile_path = os.path.abspath("./chrome_profile")
    options.add_argument(f'--user-data-dir={profile_path}')
    
    driver = uc.Chrome(options=options, use_subprocess=True, version_main=153)
    
    print("Injecting Network API Interceptor...")
    inject_network_interceptor(driver)
    
    url = "https://www.datacamp.com/"
    print(f"Opening {url} ...")
    driver.get(url)
    
    print("Browser is open. You can now log in.")
    print("The script is running in the background and will automatically bypass paywalls.")
    print("Press Ctrl+C in this terminal to close the browser and exit.")
    
    try:
        while True:
            try:
                ready_state = driver.execute_script("return document.readyState")
                if ready_state == "complete":
                    inject_continuous_paywall_remover(driver)
                    
                    # Extract logs from JS and write to file
                    logs = driver.execute_script("if(window.myCapturedLogs){ let l = window.myCapturedLogs; window.myCapturedLogs = []; return l; } return [];")
                    if logs and len(logs) > 0:
                        with open("datacamp_logs.txt", "a", encoding="utf-8") as f:
                            for log in logs:
                                f.write(str(log) + "\\n")
            except Exception:
                pass
            time.sleep(1)
    except KeyboardInterrupt:
        print("Closing browser...")
        try:
            driver.quit()
        except:
            pass

