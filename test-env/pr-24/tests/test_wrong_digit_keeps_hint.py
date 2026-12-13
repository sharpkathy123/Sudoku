"""R5/R9: a wrong digit leaves the hint on screen and turns the cell red.

Reported live: after a hint, typing a wrong number replaced the hint text
with "X doesn't belong in row Y, column Z", so the hint the player was
following disappeared. The cell's red flash was also hidden: it lasted
0.4 seconds, and on the hinted cell the hint's own colour covered it.

Checks, pressing the real Hint button and number tiles:
  - after Hint ×3, a wrong digit in the hinted cell leaves the status text
    exactly as it was, and the cell shows red (over the hint colour);
  - a screen reader still hears the message, from a hidden live region;
  - the red goes away again after a moment;
  - after Hint ×1, a wrong digit in another cell also leaves the hint;
  - with no hint on screen, the message still shows in the status area.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


def fresh(page):
    page.evaluate(
        """async () => {
            const res = await createNewPuzzleAsync('easy');
            puzzle = res.puzzle; solution = res.solution;
            buildBoard();
            currentHintState = null; currentHintLevel = 0; seenHintKeys.clear();
            setStatusText('');
        }"""
    )
    page.wait_for_timeout(100)


def type_wrong(page, r, c):
    digit = page.evaluate(f"() => [1,2,3,4,5,6,7,8,9].find(d => d !== solution[{r}][{c}])")
    page.locator(".cell").nth(r * 9 + c).click()
    page.locator("#numberBar .number-tile").nth(digit - 1).click()


def cell_state(page, r, c):
    return page.evaluate(
        f"""() => {{
            const cell = board.children[{r} * 9 + {c}];
            return {{ wrong: cell.classList.contains('wrong'),
                     bg: getComputedStyle(cell).backgroundColor,
                     filled: getCurrentGrid()[{r}][{c}] !== 0 }};
        }}"""
    )


STATUS = "() => document.getElementById('status').textContent"
RED = "rgb(254, 202, 202)"


def main():
    failures = []
    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page(viewport={"width": 430, "height": 932})
        page.on("pageerror", lambda e: failures.append(f"page error: {e}"))
        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function(
            "() => document.querySelectorAll('.cell').length === 81 "
            "&& !document.getElementById('status').textContent.includes('Generating')"
        )
        page.wait_for_timeout(300)

        # 1. Hint x3, then a wrong digit in the hinted cell.
        fresh(page)
        for _ in range(3):
            page.locator("#HintBtn").click()
        hint_text = page.evaluate(STATUS)
        r, c = page.evaluate("() => [lastShownHint.r, lastShownHint.c]")
        if page.evaluate(f"() => getCurrentGrid()[{r}][{c}]") != 0:
            failures.append(f"setup: the level 3 hint's cell Row {r+1}, Column {c+1} isn't empty")
        else:
            type_wrong(page, r, c)
            page.wait_for_timeout(150)
            state = cell_state(page, r, c)
            if page.evaluate(STATUS) != hint_text:
                failures.append(f"level 3: a wrong digit replaced the hint text with {page.evaluate(STATUS)!r}")
            if state["filled"]:
                failures.append("level 3: the wrong digit was placed")
            if not state["wrong"] or state["bg"] != RED:
                failures.append(f"level 3: the hinted cell didn't show red: {state}")
            announced = page.evaluate("() => document.getElementById('srAnnounce').textContent")
            if "doesn't belong" not in announced:
                failures.append(f"level 3: screen readers weren't told about the wrong digit: {announced!r}")
            page.wait_for_timeout(1500)
            if cell_state(page, r, c)["wrong"]:
                failures.append("level 3: the red didn't go away")
            if page.evaluate(STATUS) != hint_text:
                failures.append("level 3: the hint text went away after the red faded")

        # 2. Hint x1, then a wrong digit somewhere else.
        fresh(page)
        page.locator("#HintBtn").click()
        hint_text = page.evaluate(STATUS)
        other = page.evaluate(
            """() => { const g = getCurrentGrid();
                      for (let r = 8; r >= 0; r--) for (let c = 8; c >= 0; c--)
                          if (g[r][c] === 0 && (r !== lastShownHint.r || c !== lastShownHint.c)) return [r, c];
                      return null; }"""
        )
        type_wrong(page, *other)
        page.wait_for_timeout(150)
        if page.evaluate(STATUS) != hint_text:
            failures.append(f"level 1: a wrong digit elsewhere replaced the hint text with {page.evaluate(STATUS)!r}")
        if not cell_state(page, *other)["wrong"]:
            failures.append("level 1: the cell with the wrong digit didn't turn red")

        # 3. No hint on screen: the message still shows.
        fresh(page)
        empty = page.evaluate(
            """() => { const g = getCurrentGrid();
                      for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) if (g[r][c] === 0) return [r, c];
                      return null; }"""
        )
        type_wrong(page, *empty)
        if "doesn't belong" not in page.evaluate(STATUS):
            failures.append(f"no hint: the wrong-digit message didn't show: {page.evaluate(STATUS)!r}")

        browser.close()

    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("OK: a wrong digit leaves the hint on screen and turns the cell red")


if __name__ == "__main__":
    main()
