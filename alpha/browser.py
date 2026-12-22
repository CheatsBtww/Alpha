import ipaddress
import socket
from urllib.parse import urlsplit

from .config import CHROME


def browse(domain):
    from playwright.sync_api import sync_playwright

    if not all(
        ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(domain, 443)
    ):
        raise ValueError("Public websites only")

    def restrict(route):
        req = route.request
        url = urlsplit(req.url)
        if (
            req.method == "GET"
            and url.scheme == "https"
            and url.netloc == domain
            and req.resource_type in ("document", "stylesheet")
        ):
            route.continue_()
        else:
            route.abort()

    with sync_playwright() as driver:
        browser = driver.chromium.launch(headless=True, **({"executable_path": CHROME} if CHROME else {}))
        try:
            page = browser.new_page(
                accept_downloads=False,
                service_workers="block",
                java_script_enabled=False,
            )
            page.route("**/*", restrict)
            response = page.goto(
                "https://" + domain, timeout=12000, wait_until="domcontentloaded"
            )
            if not response or not response.ok:
                raise ValueError("Page unavailable")
            return page.locator("body").aria_snapshot(timeout=4000)[:9000]
        finally:
            browser.close()
