"""Requirement R2 (REQUIREMENTS.md): pencil marks change only in ways the
player can predict.

After Auto-Pencil, placing a correct digit must clear that cell's own
marks and remove that digit from the marks of every cell in the same row,
column and box, and nowhere else. Asking for a hint changes no marks.
With Guard Pencil on, a mark that clashes with a placed digit is refused.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

MARKS_JS = """() => [...document.querySelectorAll('.cell')].map(cell => {
    const active = [];
    for (let n = 1; n <= 9; n++) if (cell._pencilDigits[n].classList.contains('active')) active.push(n);
    return active;
})"""


def sees(a, b):
    ar, ac, br, bc = a // 9, a % 9, b // 9, b % 9
    return a != b and (ar == br or ac == bc or (ar // 3 == br // 3 and ac // 3 == bc // 3))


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

        if "OFF" in page.inner_text("#guardNotesToggle"):
            page.click("#guardNotesToggle")
        page.click("#autoPencilBtn")
        page.wait_for_timeout(300)
        before = page.evaluate(MARKS_JS)

        # Pressing Hint three times (all three levels) changes no marks.
        for _ in range(3):
            page.click("#HintBtn")
            page.wait_for_timeout(200)
        if page.evaluate(MARKS_JS) != before:
            failures.append("Asking for a hint changed the pencil marks")

        # An empty cell whose answer is still pencilled in some peer.
        target = page.evaluate(
            """(marks) => {
                const grid = getCurrentGrid();
                for (let i = 0; i < 81; i++) {
                    const r = Math.floor(i / 9), c = i % 9;
                    if (grid[r][c] !== 0) continue;
                    const v = solution[r][c];
                    for (let j = 0; j < 81; j++) {
                        const rr = Math.floor(j / 9), cc = j % 9;
                        const peer = j !== i && (rr === r || cc === c ||
                            (Math.floor(rr / 3) === Math.floor(r / 3) && Math.floor(cc / 3) === Math.floor(c / 3)));
                        if (peer && marks[j].includes(v)) return { idx: i, digit: v };
                    }
                }
                return null;
            }""",
            before,
        )
        if not target:
            failures.append("Setup failed: no cell with its answer pencilled in a peer")
        else:
            page.locator(".cell").nth(target["idx"]).click()
            page.locator("#numberBar .number-tile").nth(target["digit"] - 1).click()
            page.wait_for_timeout(300)
            after = page.evaluate(MARKS_JS)
            v = target["digit"]

            if after[target["idx"]]:
                failures.append(f"The filled cell kept pencil marks {after[target['idx']]}")
            for j in range(81):
                if j == target["idx"]:
                    continue
                if sees(target["idx"], j):
                    expected = [n for n in before[j] if n != v]
                else:
                    expected = before[j]
                if after[j] != expected:
                    where = "a cell in the same row, column or box" if sees(target["idx"], j) else "an unrelated cell"
                    failures.append(f"Cell {j}: marks went from {before[j]} to {after[j]} ({where})")
                    break

        # Guard Pencil on: a clashing mark is refused.
        clash = page.evaluate(
            """() => {
                const grid = getCurrentGrid();
                for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) {
                    if (grid[r][c] !== 0) continue;
                    for (let n = 1; n <= 9; n++) if (!isSafe(grid, r, c, n)) return { idx: r * 9 + c, digit: n };
                }
                return null;
            }"""
        )
        if clash:
            page.locator(".cell").nth(clash["idx"]).click()
            page.click("#pencilToggle")
            page.wait_for_timeout(100)
            page.locator("#numberBar .number-tile").nth(clash["digit"] - 1).click()
            page.wait_for_timeout(200)
            marks_now = page.evaluate(MARKS_JS)[clash["idx"]]
            if clash["digit"] in marks_now:
                failures.append("Guard Pencil let a clashing pencil mark through")

        browser.close()

    if failures:
        print("FAIL: pencil marks changed in an unexpected way:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: placing a digit updates exactly the right pencil marks, and Guard Pencil refuses clashes")


if __name__ == "__main__":
    main()
