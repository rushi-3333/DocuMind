"""Run with Python Playwright and Chromium. Set BASE_URL to test a local build."""
import os
from playwright.sync_api import sync_playwright, expect

url = os.environ.get("BASE_URL", "https://documind-pi-lovat.vercel.app").rstrip("/") + "/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(10000)
    page.goto(url, wait_until="domcontentloaded", timeout=90000)
    zone = page.locator(".upload-zone, .upload-pdf").first
    zone.wait_for()
    assert "4 MB" in zone.inner_text()
    assert zone.get_attribute("tabindex") == "0"
    with page.expect_file_chooser() as chooser:
        zone.press("Enter")
    chooser.value.set_files({"name":"notes.txt", "mimeType":"text/plain", "buffer":b"bad"})
    expect(page.get_by_role("alert")).to_contain_text("PDF")
    # Deterministic fixture, no data goes to a provider.
    sample = {"name": "example.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-"}
    info = {"file_name": "example.pdf", "session_id": "test", "page_count": 1, "word_count": 20, "char_count": 80, "chunk_count": 1}
    page.route("**/api/upload", lambda route: route.fulfill(json={"data": info}))
    page.locator("input[type=file]").set_input_files(sample)
    page.route("**/api/ask", lambda route: route.fulfill(status=503, json={"detail":"Try again"}), times=1)
    question = page.locator(".chat-input-form input")
    question.fill("What language?")
    question.press("Enter")
    expect(page.get_by_role("alert")).to_contain_text("Try again")
    expect(question).to_have_value("What language?")
    answer = {"answer":"Java", "sources":[{"score":0.9,"chunk":1,"excerpt":"Java example"}]}
    page.route("**/api/ask", lambda route: route.fulfill(json={"data": answer}))
    question.press("Enter")
    with page.expect_download() as download:
        page.get_by_text("Save Q&A").click()
    assert "Java example" in download.value.path().read_text()
    expect(page.get_by_role("alert")).to_have_count(0)
    browser.close()
