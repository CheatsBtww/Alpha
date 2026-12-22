"""Optional integration smoke test. Runs muted in a disposable browser."""

import os
from playwright.sync_api import sync_playwright
from alpha.player import Player, music_context

with sync_playwright() as driver:
    player = Player()
    player.driver = driver
    context = music_context(driver, test=True)
    try:
        player.context = context
        player.browser = context.browser
        player.page = context.pages[0]
        print(
            context.service_workers[0].evaluate(
                "async () => [chrome.runtime.getManifest().version, await chrome.declarativeNetRequest.getEnabledRulesets()]"
            )
        )
        assert player.browser and player.browser.is_connected()
        assert player.open() is context.pages[0]
        print(player.play([os.environ["ALPHA_TEST_VIDEO"]]))
        print(player.quality(144))
    finally:
        context.close()
