"""User journeys tested through a real browser."""
import os

import pytest
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def wait_for(browser, element_id):
    return WebDriverWait(browser, 30).until(EC.visibility_of_element_located((By.ID, element_id)))


def fill(browser, element_id, value):
    box = browser.find_element(By.ID, element_id)
    box.clear()
    box.send_keys(str(value))


def click_and_wait(browser, element):
    """Click something that loads a new page, and wait until the old page is gone."""
    old_page = browser.find_element(By.TAG_NAME, "html")
    element.click()

    def page_changed(driver):
        try:
            return driver.find_element(By.TAG_NAME, "html") != old_page and driver.execute_script(
                "return document.readyState") == "complete"
        except WebDriverException:
            return False   # the browser is in the middle of changing pages

    WebDriverWait(browser, 60).until(page_changed)


def add_course(browser, code, title, groups):
    fill(browser, "code", code)
    fill(browser, "title", title)
    fill(browser, "groups", groups)
    click_and_wait(browser, browser.find_element(By.ID, "add-course"))
    return browser.find_element(By.CLASS_NAME, "flash").text


def generate(browser, days, slots):
    fill(browser, "days", days)
    fill(browser, "slots", slots)
    fill(browser, "attempts", 300)
    click_and_wait(browser, browser.find_element(By.ID, "generate"))
    return wait_for(browser, "result").text


def test_home_page_opens(browser):
    assert "Exam Clash Solver" in browser.title
    assert browser.find_element(By.ID, "generate").is_displayed()


def test_add_and_remove_course(browser):
    assert "TST101 added" in add_course(browser, "TST101", "Testing Basics", "TST-1A")
    row = browser.find_element(By.ID, "course-TST101")
    assert "TST-1A" in row.text
    click_and_wait(browser, row.find_element(By.TAG_NAME, "button"))
    assert "TST101 removed" in browser.find_element(By.CLASS_NAME, "flash").text


def test_same_course_cannot_be_added_twice(browser):
    add_course(browser, "TST202", "First Copy", "TST-2A")
    assert "already been added" in add_course(browser, "TST202", "Second Copy", "TST-2A")


def test_timetable_has_no_clashes(browser):
    """Web, Courses, Scheduler and the database must all work together for this."""
    click_and_wait(browser, browser.find_element(By.ID, "load-sample"))
    assert "No clashes" in generate(browser, days=5, slots=2)
    for cell in browser.find_elements(By.CSS_SELECTOR, "#timetable .cell"):
        browser.implicitly_wait(0)
        exams = cell.find_elements(By.CLASS_NAME, "exam")
        groups = [g for exam in exams for g in exam.get_attribute("data-groups").split(",")]
        assert len(groups) == len(set(groups)), "a group has two papers in one slot"


def test_impossible_timetable_shows_warning(browser):
    click_and_wait(browser, browser.find_element(By.ID, "load-sample"))
    assert "could not be avoided" in generate(browser, days=1, slots=1)


def test_timetable_is_saved_in_history(browser):
    click_and_wait(browser, browser.find_element(By.ID, "load-sample"))
    generate(browser, days=6, slots=2)
    name = browser.find_element(By.TAG_NAME, "h1").text
    click_and_wait(browser, browser.find_element(By.ID, "nav-history"))
    assert name in browser.find_element(By.ID, "history").text


@pytest.mark.skipif(os.getenv("DEMO_FAIL") != "1", reason="only used to demonstrate a failing pipeline")
def test_deliberate_failure_for_demo(browser):
    assert "Wrong title" in browser.title, "Deliberate failure: a screenshot must be saved"
