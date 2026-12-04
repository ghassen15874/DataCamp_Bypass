# DataCamp_Bypass

Python automation script using `undetected-chromedriver` and Chrome DevTools Protocol (CDP) to launch a persistent Chrome session, intercept and log client-side `fetch` / `XMLHttpRequest` responses, and clean up overlay/paywall DOM elements via a `MutationObserver`.

## Project Structure

- `domChange.py` — Main script that initializes `undetected_chromedriver`, injects the CDP network interceptor and DOM observer, and logs captured API previews to `datacamp_logs.txt`.
- `requirements.txt` — Python dependencies.
- `Backup/` — Previous script versions kept for reference.

## Setup & Usage

1. Create and activate a virtual environment:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run the script:

   ```bash
   ./venv/bin/python domChange.py
   ```

   Browser session data is stored locally in `chrome_profile/` (excluded from Git via `.gitignore`). Press `Ctrl+C` in the terminal to stop the script and close the browser.

## Disclaimer

This project is provided for educational and research purposes only.
