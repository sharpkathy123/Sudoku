"""Requirement test (REQUIREMENTS.md R6): the board marks what a hint's
words point at. A Direct Reveal names its cell from level 1, and a Pencil
Mark Check names its cell at level 2, so the board selects and outlines
that cell from those levels. Only the digit waits for level 3.

Reported: a Direct Reveal's "Hint 2 of 3" named Row 1, Column 4 but left
the player to find it on the board.

Neither hint comes up on demand in a normal game, so this swaps in the
hint that Hint picks (selectHint) for one built by the game's own
functions, then presses Hint three times.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

STATE = """() => {
    const h = lastShownHint;
    const cell = board.children[h.r * 9 + h.c];
    return {
        selected: cell.classList.contains('selected'),
        traced: cell.classList.contains('hint-trace'),
        status: document.getElementById('status').textContent,
        digit: h.val,
    };
}"""

CASES = {
    "Direct Reveal": ("findDirectRevealFallback(getCurrentGrid(), solution)", 1),
    "Pencil Mark Check": (
        "(() => { const g = getCurrentGrid(); for (let i = 0; i < 81; i++) { const r = Math.floor(i / 9), c = i % 9;"
        " if (!g[r][c]) return pencilMarkCheckHint({ r, c, digit: solution[r][c] }); } })()",
        2,
    ),
}


def main():
    failures = []
    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        for name, (build, from_level) in CASES.items():
            page = browser.new_page()
            page.on("pageerror", lambda e: failures.append(f"page error: {e}"))
            page.goto(f"{base_url}/index.html", wait_until="networkidle")
            page.wait_for_function(
                "() => document.querySelectorAll('.cell').length === 81 "
                "&& !document.getElementById('status').textContent.includes('Generating')"
            )
            page.wait_for_timeout(200)
            page.evaluate(f"() => {{ const h = {build}; selectHint = () => h; }}")
            for level in (1, 2, 3):
                page.click("#HintBtn")
                page.wait_for_timeout(120)
                s = page.evaluate(STATE)
                where = f"{name}, level {level}"
                if f"Hint {level} of 3" not in s["status"]:
                    failures.append(f"{where}: status shows {s['status']!r}")
                marked = s["selected"] and s["traced"]
                if level >= from_level and not marked:
                    failures.append(f"{where}: the words name the cell but the board doesn't select and outline it")
                if level < from_level and (s["selected"] or s["traced"]):
                    failures.append(f"{where}: the board marks the cell before the words name it")
            page.close()
        browser.close()

    if failures:
        print("FAIL: the board doesn't mark the cell a hint's words name:")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("PASS: Direct Reveal marks its cell from level 1 and a Pencil Mark Check from level 2")


if __name__ == "__main__":
    main()
