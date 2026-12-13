"""R5: a wrong digit keeps Hint on the step it was showing.

Reported live: after Hint had shown a step in full (level 3), the player
typed a wrong number, which the game refuses. The next Hint press then
moved on to a different step, as if the first one had been made. A wrong
digit shows the player hasn't made the step yet, so Hint now stays on it.

Checks, on a fresh puzzle, pressing the real Hint button and number tiles:
  - Hint ×3, then a wrong digit in the hinted cell: the next press shows
    the same step at level 3 again, not a different step;
  - the same after a wrong digit in some other empty cell;
  - with no mistake, the next press after level 3 still moves on when
    another step exists (the existing behaviour);
  - a wrong digit at level 1 leaves the next press at level 2 of the
    same step.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


STATE = "() => ({ key: lastShownHint ? hintSeenKey(lastShownHint) : null, level: currentHintLevel })"


def press_hint(page, times=1):
    for _ in range(times):
        page.locator("#HintBtn").click()
    return page.evaluate(STATE)


def type_wrong(page, r, c):
    digit = page.evaluate(f"() => [1,2,3,4,5,6,7,8,9].find(d => d !== solution[{r}][{c}])")
    page.locator(".cell").nth(r * 9 + c).click()
    page.locator("#numberBar .number-tile").nth(digit - 1).click()
    placed = page.evaluate(f"() => getCurrentGrid()[{r}][{c}]")
    return placed


def fresh(page, diff):
    page.evaluate(
        f"""async () => {{
            const res = await createNewPuzzleAsync('{diff}');
            puzzle = res.puzzle; solution = res.solution;
            buildBoard();
            currentHintState = null; currentHintLevel = 0; seenHintKeys.clear();
            setStatusText('');
        }}"""
    )
    page.wait_for_timeout(100)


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

        for diff in ("easy", "medium"):
            # 1. Wrong digit in the hinted cell after level 3.
            fresh(page, diff)
            first = press_hint(page, 3)
            if first["level"] != 3:
                failures.append(f"{diff}: three presses didn't reach level 3: {first}")
                continue
            r, c = page.evaluate("() => [lastShownHint.r, lastShownHint.c]")
            if page.evaluate(f"() => getCurrentGrid()[{r}][{c}]") == 0:
                if type_wrong(page, r, c) != 0:
                    failures.append(f"{diff}: a wrong digit was placed in Row {r+1}, Column {c+1}")
                after = press_hint(page)
                if after != first:
                    failures.append(f"{diff}: after a wrong digit in the hinted cell, Hint showed {after} instead of {first}")
                status = page.evaluate("() => document.getElementById('status').textContent")
                tier3 = page.evaluate("() => lastShownHint.tier3")
                if tier3 not in status:
                    failures.append(f"{diff}: the repeated hint isn't the full level 3 text: {status!r}")

            # 2. Wrong digit in some other empty cell after level 3.
            fresh(page, diff)
            first = press_hint(page, 3)
            other = page.evaluate(
                """() => { const g = getCurrentGrid();
                          for (let r = 8; r >= 0; r--) for (let c = 8; c >= 0; c--)
                              if (g[r][c] === 0 && (r !== lastShownHint.r || c !== lastShownHint.c)) return [r, c];
                          return null; }"""
            )
            type_wrong(page, *other)
            after = press_hint(page)
            if after != first:
                failures.append(f"{diff}: after a wrong digit elsewhere, Hint showed {after} instead of {first}")

            # 3. No mistake: the next press after level 3 moves on, when it can.
            fresh(page, diff)
            first = press_hint(page, 3)
            nxt = press_hint(page)
            if nxt["key"] == first["key"]:
                failures.append(f"{diff}: with no mistake, Hint repeated {first} instead of moving on")

            # 4. Wrong digit at level 1: the next press is level 2 of the same step.
            fresh(page, diff)
            first = press_hint(page, 1)
            r, c = page.evaluate("() => [lastShownHint.r, lastShownHint.c]")
            if page.evaluate(f"() => getCurrentGrid()[{r}][{c}]") == 0:
                type_wrong(page, r, c)
            after = press_hint(page)
            if after["key"] != first["key"] or after["level"] != 2:
                failures.append(f"{diff}: after a wrong digit at level 1, Hint showed {after}, expected level 2 of {first['key']}")

        browser.close()

    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("OK: a wrong digit keeps Hint on the step it was showing")


if __name__ == "__main__":
    main()
