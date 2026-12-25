"""Opens Chrome for every test and saves a screenshot when a test fails."""
import os
import time
from pathlib import Path

import pytest
from selenium import webdriver

APP_URL = os.getenv("APP_URL", "http://localhost:5000")
SELENIUM_URL = os.getenv("SELENIUM_URL", "")
REPORT_DIR = Path(os.getenv("REPORT_DIR", "/reports"))


def open_browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1280,1000")
    if os.getenv("CHROME_BINARY"):
        options.binary_location = os.environ["CHROME_BINARY"]
    if not SELENIUM_URL:
        return webdriver.Chrome(options=options)
    # The Selenium container needs a few seconds to start, so keep trying
    last_error = None
    for _ in range(30):
        try:
            return webdriver.Remote(SELENIUM_URL, options=options)
        except Exception as exc:
            last_error = exc
            time.sleep(2)
    raise last_error


@pytest.fixture
def browser():
    driver = open_browser()
    driver.implicitly_wait(5)
    driver.get(APP_URL)
    yield driver
    driver.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "browser" in item.funcargs:
        folder = REPORT_DIR / "screenshots"
        folder.mkdir(parents=True, exist_ok=True)
        item.funcargs["browser"].save_screenshot(str(folder / f"{item.name}.png"))
