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
    This intercepts fetch and XHR requests and modifies the JSON responses to trick
    the React frontend into thinking the user has an active subscription.
    """
    interceptor_js = """
    // Proxy fetch requests
    const originalFetch = window.fetch;
    window.fetch = async function() {
        const response = await originalFetch.apply(this, arguments);
        const clonedResponse = response.clone();
        
        try {
            const url = arguments[0];
            if (typeof url === 'string' && url.includes('datacamp.com')) {
                const contentType = response.headers.get('content-type');
                if (contentType && contentType.includes('application/json')) {
                    const bodyText = await clonedResponse.text();
                    
                    // Look for common subscription/paywall flags
                    if (bodyText.includes('has_active_subscription') || bodyText.includes('is_premium') || bodyText.includes('locked')) {
                        let newBody = bodyText
                            .replace(/"has_active_subscription":\\s*false/g, '"has_active_subscription":true')
                            .replace(/"is_premium":\\s*false/g, '"is_premium":true')
                            .replace(/"paywall_active":\\s*true/g, '"paywall_active":false')
                            .replace(/"locked":\\s*true/g, '"locked":false')
                            .replace(/"has_access":\\s*false/g, '"has_access":true');
                            
                        return new Response(newBody, {
                            status: response.status,
                            statusText: response.statusText,
                            headers: response.headers
                        });
                    }
                }
            }
        } catch (e) {
            // Ignore parsing errors and return original response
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
                        if (text.includes('has_active_subscription') || text.includes('is_premium') || text.includes('locked')) {
                            let newBody = text
                                .replace(/"has_active_subscription":\\s*false/g, '"has_active_subscription":true')
                                .replace(/"is_premium":\\s*false/g, '"is_premium":true')
                                .replace(/"paywall_active":\\s*true/g, '"paywall_active":false')
                                .replace(/"locked":\\s*true/g, '"locked":false')
                                .replace(/"has_access":\\s*false/g, '"has_access":true');
                            
                            Object.defineProperty(this, 'responseText', { writable: true, value: newBody });
                            Object.defineProperty(this, 'response', { writable: true, value: newBody });
                        }
                    }
                } catch(e) {}
            }
        });
        return originalXHRSend.apply(this, arguments);
    };
    """
    
    # Inject the script to evaluate on every new document (before any page scripts run)
    driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
        'source': interceptor_js
    })

def inject_continuous_paywall_remover(driver):
    """
    Injects a MutationObserver using JavaScript as a fallback visual cleanup.
    """
    js_code = """
    // Prevent running if the page is completely empty
    if (!document.body) return;

    function removeAnnoyingElements() {
        const paywall = document.querySelector('article.dc-paywall-container');
        if (paywall) {
            paywall.style.setProperty('display', 'none', 'important');
            const dialog = paywall.closest('[role="dialog"]') || paywall.closest('[class*="Modal"]');
            if (dialog) {
                dialog.style.setProperty('display', 'none', 'important');
                dialog.style.setProperty('pointer-events', 'none', 'important');
            }
        }

        const overlay = document.querySelector('div[data-testid="modal-overlay"]');
        if (overlay) {
            overlay.style.setProperty('display', 'none', 'important');
            overlay.style.setProperty('pointer-events', 'none', 'important');
        }
        
        if (document.body) {
            if (document.body.style.overflow === 'hidden' || document.body.style.overflow === '') {
                document.body.style.overflow = 'auto';
            }
            if (document.body.style.pointerEvents === 'none') {
                document.body.style.pointerEvents = 'auto';
            }
        }
        
        const rootElements = document.querySelectorAll('#root, #__next, #app');
        rootElements.forEach(el => {
            if (el.style.pointerEvents === 'none') {
                el.style.pointerEvents = 'auto';
            }
        });

        document.querySelectorAll('button').forEach(btn => {
            if (btn.disabled) btn.disabled = false;
            btn.classList.remove('disabled');
            btn.removeAttribute('aria-disabled');
            btn.style.setProperty('pointer-events', 'auto', 'important');
            
            let parent = btn.parentElement;
            for (let i = 0; i < 3; i++) {
                if (parent && parent !== document.body) {
                    parent.style.setProperty('pointer-events', 'auto', 'important');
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
    driver = uc.Chrome(options=options, use_subprocess=True, version_main=147)
    
    # 1. Inject the network interceptor BEFORE navigating to the URL
    print("Injecting Network API Interceptor...")
    inject_network_interceptor(driver)
    
    url = "https://www.datacamp.com/"
    print(f"Opening {url} ...")
    driver.get(url)
    
    print("Browser is open. You can now log in.")
    print("The script is running in the background and will automatically bypass paywalls.")
    print("Press Ctrl+C in this terminal to close the browser and exit.")
    
    # 2. Keep the browser open indefinitely and run the visual fallback
    try:
        while True:
            try:
                ready_state = driver.execute_script("return document.readyState")
                if ready_state == "complete":
                    inject_continuous_paywall_remover(driver)
            except Exception:
                pass
            time.sleep(1)
    except KeyboardInterrupt:
        print("Closing browser...")
        try:
            driver.quit()
        except:
            pass

