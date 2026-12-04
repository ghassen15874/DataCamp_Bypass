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

def inject_continuous_paywall_remover(driver):
    """
    Injects a MutationObserver using JavaScript.
    This constantly watches the page for the paywall and overlay,
    and removes them instantly whenever they appear (even without scrolling).
    """
    js_code = """
    // Prevent running if the page is completely empty
    if (!document.body) return;

    function removeAnnoyingElements() {
        // Find the paywall and hide it, plus its parent modal containers that might intercept clicks
        const paywall = document.querySelector('article.dc-paywall-container');
        if (paywall) {
            paywall.style.setProperty('display', 'none', 'important');
            // Hide the parent dialog wrapper which is likely blocking clicks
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
        
        // Ensure scrolling and clicking aren't locked by the modal
        if (document.body) {
            if (document.body.style.overflow === 'hidden' || document.body.style.overflow === '') {
                document.body.style.overflow = 'auto';
            }
            if (document.body.style.pointerEvents === 'none') {
                document.body.style.pointerEvents = 'auto';
            }
        }
        
        // Try to unlock #root or #__next if the site uses them
        const rootElements = document.querySelectorAll('#root, #__next, #app');
        rootElements.forEach(el => {
            if (el.style.pointerEvents === 'none') {
                el.style.pointerEvents = 'auto';
            }
        });

        // The paywall often wraps the exercise area or the submit button in a container 
        // with pointer-events: none, disabling interaction. Let's force them back to auto.
        document.querySelectorAll('button').forEach(btn => {
            // Re-enable the button if it was disabled via HTML
            if (btn.disabled) btn.disabled = false;
            
            // Remove 'disabled' class or aria-disabled if they use that
            btn.classList.remove('disabled');
            btn.removeAttribute('aria-disabled');
            
            // Force pointer-events on the button
            btn.style.setProperty('pointer-events', 'auto', 'important');
            
            // Force pointer-events on the button's immediate parents (up to 3 levels)
            // to break through any styled-component wrappers (like css-1h61spa)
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
    # use_subprocess=True is heavily recommended to bypass Cloudflare
    # version_main=147 forces undetected_chromedriver to download the driver matching your Chrome version
    driver = uc.Chrome(options=options, use_subprocess=True, version_main=147)
    
    # 1. Open the website (you can change this to the exact URL you want)
    url = "https://www.datacamp.com/"
    print(f"Opening {url} ...")
    driver.get(url)
    
    print("Browser is open. You can now log in.")
    print("The script is running in the background and will automatically remove the overlays.")
    print("Press Ctrl+C in this terminal to close the browser and exit.")
    
    # 2. Keep the browser open indefinitely so you can interact
    try:
        while True:
            try:
                # Only inject if the page is fully loaded to prevent breaking navigation
                ready_state = driver.execute_script("return document.readyState")
                if ready_state == "complete":
                    inject_continuous_paywall_remover(driver)
            except Exception:
                # Ignore errors if the browser is loading or closed
                pass
            
            # Wait 1 second before checking again
            time.sleep(1)
    except KeyboardInterrupt:
        print("Closing browser...")
        try:
            driver.quit()
        except:
            pass
