"""Requirement R4 (REQUIREMENTS.md): only a correct digit ever lands on the
board, and given cells can't be changed.

Types a wrong digit into an empty cell and any digit into a given cell,
and checks that neither cell changes. Then types the right digit and
checks that it lands.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


def main():
    failures = []

    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page()
        page.on("pageerror", lambda e: failures.append(f"page error: {e}"))

        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function(
            "() => document.querySelectorAll('.cell').length === 81 "
            "&& !document.getElementById('status').textContent.includes('Generating')"
        )
        page.wait_for_timeout(500)

        info = page.evaluate(
            """() => {
                const grid = getCurrentGrid();
                let empty = null, given = null;
                for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) {
                    if (!empty && grid[r][c] === 0) empty = { idx: r * 9 + c, answer: solution[r][c] };
                    if (!given && givenMask[r][c]) given = { idx: r * 9 + c, value: grid[r][c] };
                }
                return { empty, given };
            }"""
        )
        value_at = lambda idx: page.evaluate(f"() => getCurrentGrid()[Math.floor({idx}/9)][{idx}%9]")

        wrong = 1 if info["empty"]["answer"] != 1 else 2
        page.locator(".cell").nth(info["empty"]["idx"]).click()
        page.locator("#numberBar .number-tile").nth(wrong - 1).click()
        page.wait_for_timeout(200)
        if value_at(info["empty"]["idx"]) != 0:
            failures.append("A wrong digit landed on the board")

        other = 1 if info["given"]["value"] != 1 else 2
        page.locator(".cell").nth(info["given"]["idx"]).click()
        page.locator("#numberBar .number-tile").nth(other - 1).click()
        page.wait_for_timeout(200)
        if value_at(info["given"]["idx"]) != info["given"]["value"]:
            failures.append("A given cell was changed")

        page.locator(".cell").nth(info["empty"]["idx"]).click()
        page.locator("#numberBar .number-tile").nth(info["empty"]["answer"] - 1).click()
        page.wait_for_timeout(200)
        if value_at(info["empty"]["idx"]) != info["empty"]["answer"]:
            failures.append("The correct digit didn't land")

        browser.close()

    if failures:
        print("FAIL: digit entry is broken:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: wrong digits and changes to givens are refused, and the right digit lands")


if __name__ == "__main__":
    main()
