"""Requirement R6 (REQUIREMENTS.md): leaving and coming back restores the
game exactly as it was.

Places a correct digit, adds a pencil mark, turns Guard Pencil off, then
reloads the page and checks that the puzzle, the answer key, every placed
digit, every pencil mark, the difficulty and the Guard Pencil setting all
come back unchanged.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

SNAPSHOT_JS = """() => {
    const marks = [...document.querySelectorAll('.cell')].map(cell => {
        const active = [];
        for (let n = 1; n <= 9; n++) if (cell._pencilDigits[n].classList.contains('active')) active.push(n);
        return active;
    });
    return {
        grid: getCurrentGrid(),
        marks,
        puzzle,
        solution,
        difficulty: document.getElementById('difficulty').value,
        guard: guardNotesMode,
    };
}"""

READY_JS = (
    "() => document.querySelectorAll('.cell').length === 81 "
    "&& !document.getElementById('status').textContent.includes('Generating')"
)


def main():
    failures = []

    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page()
        page.on("pageerror", lambda e: failures.append(f"page error: {e}"))

        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function(READY_JS)
        page.wait_for_timeout(500)

        # Two different empty cells: one to fill, one to pencil-mark.
        cells = page.evaluate(
            """() => {
                const grid = getCurrentGrid();
                const empty = [];
                for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) if (grid[r][c] === 0) empty.push([r, c]);
                const [fr, fc] = empty[0];
                const filled = { idx: fr * 9 + fc, digit: solution[fr][fc] };
                grid[fr][fc] = filled.digit;
                for (const [r, c] of empty.slice(1)) {
                    for (let n = 1; n <= 9; n++) {
                        if (isSafe(grid, r, c, n)) return { filled, marked: { idx: r * 9 + c, digit: n } };
                    }
                }
            }"""
        )

        page.locator(".cell").nth(cells["filled"]["idx"]).click()
        page.locator("#numberBar .number-tile").nth(cells["filled"]["digit"] - 1).click()
        page.wait_for_timeout(200)

        page.locator(".cell").nth(cells["marked"]["idx"]).click()
        page.click("#pencilToggle")
        page.wait_for_timeout(100)
        page.locator("#numberBar .number-tile").nth(cells["marked"]["digit"] - 1).click()
        page.wait_for_timeout(200)
        page.click("#pencilToggle")

        if "ON" in page.inner_text("#guardNotesToggle"):
            page.click("#guardNotesToggle")
        page.wait_for_timeout(200)

        before = page.evaluate(SNAPSHOT_JS)
        if before["marks"][cells["marked"]["idx"]] != [cells["marked"]["digit"]]:
            failures.append("Setup failed: the pencil mark wasn't added")
        if before["guard"]:
            failures.append("Setup failed: Guard Pencil didn't turn off")

        page.reload(wait_until="networkidle")
        page.wait_for_function(READY_JS)
        page.wait_for_timeout(500)
        after = page.evaluate(SNAPSHOT_JS)

        for key in ("puzzle", "solution", "grid", "marks", "difficulty", "guard"):
            if before[key] != after[key]:
                failures.append(f"{key} changed when the game was resumed")

        browser.close()

    if failures:
        print("FAIL: resuming didn't restore the game exactly:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: digits, pencil marks, difficulty and Guard Pencil all come back after a reload")


if __name__ == "__main__":
    main()
