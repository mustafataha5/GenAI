"""Optional browser checks. Set PLAYGROUND_BROWSER=1 after installing Chromium."""
import json
import os
from threading import Thread

import pytest
from werkzeug.serving import make_server

pytestmark = pytest.mark.skipif(
    os.getenv("PLAYGROUND_BROWSER") != "1", reason="Optional Chromium tests"
)


@pytest.fixture
def page(client):
    from playwright.sync_api import sync_playwright

    server = make_server("127.0.0.1", 0, client.application, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            tab = browser.new_page()
            tab.set_default_timeout(5000)
            tab.goto(f"http://127.0.0.1:{server.server_port}/")
            tab.wait_for_selector("#generate-btn:enabled")
            yield tab
            browser.close()
    finally:
        server.shutdown()
        thread.join()


def test_switch_and_generate(page, reply):
    from playwright.sync_api import expect

    page.fill("#prompt", "Great app")
    assert page.locator("#model option:disabled").count() == 2
    page.select_option("#output-format", "json")
    assert page.is_disabled("#stream")
    answer = {"summary": "Positive", "sentiment": 90, "response": "Thank you."}
    reply(json.dumps(answer))
    page.click("#generate-btn")
    expect(page.locator("#status-dot")).to_have_class("status-dot is-success")
    assert json.loads(page.text_content("#response")) == answer
    page.select_option("#output-format", "text")
    assert page.is_checked("#stream") and page.is_enabled("#stream")
    reply("أهلاً", " بالعالم")
    page.press("#prompt", "Control+Enter")
    expect(page.locator("#response")).to_have_text("أهلاً بالعالم")
    page.click(".toggle-switch")
    reply("Complete answer")
    page.click("#generate-btn")
    expect(page.locator("#response")).to_have_text("Complete answer")


def test_reset_and_mobile_layout(page):
    page.set_viewport_size({"width": 375, "height": 800})
    page.fill("#prompt", "Keep me")
    page.fill("#num-predict", "400")
    page.click("#reset-settings")
    assert page.input_value("#num-predict") == "300"
    assert page.input_value("#prompt") == "Keep me"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
