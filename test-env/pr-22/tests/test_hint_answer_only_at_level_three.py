"""Requirement test (REQUIREMENTS.md R6): Hint narrows down from level 1
to level 3, and the answer shows only at level 3, on the board as well as
in words.

A player reported that there was no reason to have three levels when the
cell's digit was already known before "Hint 3 of 3": from level 1 the
board selected and outlined the cell to fill, and level 2's wording named
the digit, so together they gave the answer away.

This plays several hints on a fresh board. For each one, at levels 1 and 2:
- a placement's cell isn't selected, outlined or focused, and the status
  never names both that cell and its digit;
- for an elimination, a cell outside the pattern that changes isn't
  outlined.
At level 3 the placement's cell is selected, outlined and focused, so the
player can type the answer, and then the test places it and goes on.
"""
import re
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

LABEL = re.compile(r"\b(Rows?|Columns?|Cols?|Box(es)?) \d+((?: and|,) \d+)*")


def names_answer(text, r, c, val):
    names_cell = re.search(rf"Row {r + 1}, Col(umn)? {c + 1}\b", text)
    names_digit = re.search(rf"\b{val}\b", LABEL.sub("", text).replace("1 through 9", ""))
    return bool(names_cell and names_digit)


STATE = """() => {
    const h = lastShownHint;
    const t = { r: h.r, c: h.c };
    const cell = board.children[t.r * 9 + t.c];
    const inPattern = e => (h.highlightCells || []).some(p => p.r === e.r && p.c === e.c);
    return {
        r: t.r, c: t.c, val: h.val, method: h.method,
        elimination: !!h.eliminate,
        selected: cell.classList.contains('selected'),
        traced: cell.classList.contains('hint-trace'),
        focused: document.activeElement === cell,
        changedOutlined: (h.eliminate || []).filter(e => !inPattern(e))
            .some(e => board.children[e.r * 9 + e.c].classList.contains('hint-trace')),
        status: document.getElementById('status').textContent,
    };
}"""


def main():
    failures = []
    placements = 0

    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page()
        page.on("pageerror", lambda e: failures.append(f"page error: {e}"))
        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function(
            "() => document.querySelectorAll('.cell').length === 81 "
            "&& !document.getElementById('status').textContent.includes('Generating')"
        )
        page.wait_for_timeout(300)

        for step in range(8):
            for level in (1, 2):
                page.click("#HintBtn")
                page.wait_for_timeout(120)
                s = page.evaluate(STATE)
                where = f"hint {step + 1} ({s['method']}) level {level}"
                if f"Hint {level} of 3" not in s["status"]:
                    failures.append(f"{where}: status shows {s['status']!r}")
                if s["elimination"]:
                    if s["changedOutlined"]:
                        failures.append(f"{where}: a cell to change is outlined before level 3")
                    continue
                if s["method"] == "Direct Reveal":
                    continue
                if s["selected"] or s["traced"] or s["focused"]:
                    failures.append(f"{where}: the cell to fill is selected, outlined or focused before level 3")
                if names_answer(s["status"], s["r"], s["c"], s["val"]):
                    failures.append(f"{where}: the words give the cell and its digit before level 3: {s['status']!r}")

            page.click("#HintBtn")
            page.wait_for_timeout(120)
            s = page.evaluate(STATE)
            where = f"hint {step + 1} ({s['method']}) level 3"
            if "Hint 3 of 3" not in s["status"]:
                failures.append(f"{where}: status shows {s['status']!r}")
            if s["elimination"]:
                break
            placements += 1
            if not (s["selected"] and s["traced"] and s["focused"]):
                failures.append(f"{where}: the answer cell isn't selected, outlined and focused at level 3")
            page.locator("#numberBar .number-tile").nth(s["val"] - 1).click()
            page.wait_for_timeout(150)
            if page.evaluate(f"() => getCurrentGrid()[{s['r']}][{s['c']}]") != s["val"]:
                failures.append(f"{where}: typing the answer after level 3 didn't place it")
                break

        browser.close()

    if placements == 0:
        failures.append("no placement hint came up, so nothing was checked")
    if failures:
        print("FAIL: Hint shows the answer before level 3:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print(f"PASS: across {placements} placement hints the answer showed only at level 3, in words and on the board")


if __name__ == "__main__":
    main()
