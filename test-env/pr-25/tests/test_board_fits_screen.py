"""Requirement test (REQUIREMENTS.md R9): the whole board stays on screen.

A player on a wide but short window (an iPad with the app in a window)
found the board's bottom rows below the edge of the screen, and kept
having to scroll it back while tapping Hint; making the window skinnier
helped only because the board was sized by the window's width alone.
The board now also fits the window's height, and a quick double tap
(three taps on Hint) can't zoom or scroll the page.

For windows of many shapes this checks, with the page at the top:
- the board's bottom edge is inside the window, unless the cells are
  already at their 30px floor for tapping;
- there's no sideways scrolling, and a cell's digit fits inside it;
- it still fits after Hint is pressed three times and a control's label
  changes, and once the window is resized;
- the page turns off double-tap zoom (touch-action: manipulation).
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

SHAPES = [
    (615, 1000),   # iPad, app in a window, as reported
    (1180, 820),   # iPad landscape
    (820, 1180),   # iPad portrait
    (1024, 768),
    (1280, 720),
    (1366, 768),
    (1440, 900),
    (390, 844),
    (430, 932),
    (320, 568),
]

MEASURE = """() => {
    const b = document.getElementById('board').getBoundingClientRect();
    const cell = document.querySelector('.cell').getBoundingClientRect();
    const value = document.querySelector('.cell .cell-value');
    return {
        boardBottom: b.bottom + window.scrollY,
        cell: cell.width,
        font: parseFloat(getComputedStyle(value).fontSize),
        innerHeight: window.innerHeight,
        overflowX: document.documentElement.scrollWidth - window.innerWidth,
        touchAction: getComputedStyle(document.documentElement).touchAction,
    };
}"""


def check(m, where, failures):
    if m["boardBottom"] > m["innerHeight"] + 1 and m["cell"] > 30.5:
        failures.append(
            f"{where}: the board's bottom is at {m['boardBottom']:.0f}px but the window is "
            f"{m['innerHeight']}px tall, with cells of {m['cell']:.1f}px that could shrink"
        )
    if m["overflowX"] > 1:
        failures.append(f"{where}: {m['overflowX']:.0f}px of sideways scrolling")
    if m["font"] > m["cell"]:
        failures.append(f"{where}: a {m['font']:.0f}px digit doesn't fit a {m['cell']:.0f}px cell")


def main():
    failures = []
    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        for width, height in SHAPES:
            where = f"{width} by {height}"
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("pageerror", lambda e, where=where: failures.append(f"{where}: page error: {e}"))
            page.goto(f"{base_url}/index.html", wait_until="networkidle")
            page.wait_for_function(
                "() => document.querySelectorAll('.cell').length === 81 "
                "&& !document.getElementById('status').textContent.includes('Generating')"
            )
            page.wait_for_timeout(200)
            m = page.evaluate(MEASURE)
            print(f"{where}: cell {m['cell']:.1f}px, board bottom {m['boardBottom']:.0f} of {m['innerHeight']}")
            check(m, where, failures)
            if m["touchAction"] != "manipulation":
                failures.append(f"{where}: double-tap zoom isn't turned off (touch-action is {m['touchAction']!r})")

            for _ in range(3):
                page.click("#HintBtn")
                page.wait_for_timeout(100)
            page.click("#guardNotesToggle")
            page.wait_for_timeout(200)
            check(page.evaluate(MEASURE), f"{where} after Hint and Guard Pencil", failures)
            page.close()

        # Resizing a window refits the board.
        page = browser.new_page(viewport={"width": 615, "height": 1200})
        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function("() => document.querySelectorAll('.cell').length === 81")
        page.set_viewport_size({"width": 615, "height": 760})
        page.wait_for_timeout(300)
        check(page.evaluate(MEASURE), "615 by 760 after shrinking from 1200", failures)
        browser.close()

    if failures:
        print("FAIL: the board doesn't stay on screen:")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("PASS: the whole board fits the window's height and width at every shape tried, and double-tap zoom is off")


if __name__ == "__main__":
    main()
