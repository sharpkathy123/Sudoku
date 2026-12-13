"""Requirement R3 (REQUIREMENTS.md): nothing the player does reaches the
board while a new puzzle is being made, and only the newest request's
puzzle is shown.

Before this was fixed, tapping New Game twice quickly (or changing the
level while a puzzle was being made) ended the first generation early and
unlocked the old board while the second puzzle was still on its way.
Digits typed on the keyboard reached the old board even while it looked
locked, and anything entered was lost when the new puzzle appeared.

The test replaces createNewPuzzleAsync() with one that waits until the
test lets it finish, so the timing is the same on every run. It changes
the level, taps New Game again, lets the first (older) request finish,
and then checks: the board is still locked, the older puzzle wasn't
shown, and taps, digit keys, arrow keys and every board shortcut change
nothing. Then it lets the newest request finish and checks that its
puzzle is the one shown and the board is unlocked. It also checks that a
tapped New Game asks first when the board has progress, and doesn't when
it hasn't.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

SNAPSHOT_JS = """() => JSON.stringify({
    values: [...board.children].map(c => c.querySelector('.cell-value').textContent),
    marks: [...board.children].map(c => playerPencilMarksAt(+c.dataset.row, +c.dataset.col).join('')),
    puzzle,
    hint: currentHintState,
})"""


def main():
    failures = []
    dialogs = []

    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page()
        page.on("pageerror", lambda e: failures.append(f"page error: {e}"))

        def on_dialog(d):
            dialogs.append(d.message)
            d.dismiss()

        page.on("dialog", on_dialog)
        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function(
            "() => document.querySelectorAll('.cell').length === 81 "
            "&& !document.getElementById('status').textContent.includes('Generating')"
        )
        page.wait_for_timeout(300)

        # A tapped New Game on a board with no progress doesn't ask.
        page.evaluate(
            """() => {
                window.__realCreate = createNewPuzzleAsync;
                window.__pending = [];
                window.__built = 0;
                const realBuild = buildBoard;
                window.buildBoard = function (...a) { window.__built++; return realBuild.apply(this, a); };
                window.createNewPuzzleAsync = (diff) => new Promise(resolve => window.__pending.push({ diff, resolve }));
            }"""
        )
        dialogs.clear()
        page.click("#newGameBtn")
        page.wait_for_timeout(50)
        if dialogs:
            failures.append(f"New Game asked for confirmation on a board with no progress: {dialogs}")
        if page.evaluate("() => window.__pending.length") != 1:
            failures.append("a tapped New Game on a fresh board didn't start a new puzzle")
        # Let that one finish so we start from an unlocked board.
        page.evaluate("async () => { const p = window.__pending.shift(); p.resolve(await window.__realCreate('easy')); }")
        page.wait_for_function("() => !puzzleGenerating")

        # Make some progress: one correct digit and one pencil mark.
        page.evaluate(
            """() => {
                const empties = [];
                for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) if (!puzzle[r][c]) empties.push([r, c]);
                const [r1, c1] = empties[0];
                onCellClick(board.children[r1 * 9 + c1]);
                numberBar.children[solution[r1][c1] - 1].click();
                const [r2, c2] = empties[1];
                togglePencilMark(board.children[r2 * 9 + c2], solution[r2][c2]);
            }"""
        )

        # A tapped New Game with progress asks; dismissing it keeps the board.
        dialogs.clear()
        before = page.evaluate(SNAPSHOT_JS)
        page.click("#newGameBtn")
        page.wait_for_timeout(50)
        if not dialogs:
            failures.append("New Game was tapped with progress on the board and didn't ask first")
        if page.evaluate(SNAPSHOT_JS) != before or page.evaluate("() => window.__pending.length"):
            failures.append("cancelling New Game's confirmation still started a new puzzle")

        # Changing the level with progress asks too; declining keeps the level and the board.
        dialogs.clear()
        level_before = page.evaluate("() => difficultySelect.value")
        other = "hard" if level_before != "hard" else "easy"
        page.select_option("#difficulty", other)
        page.wait_for_timeout(50)
        if not dialogs:
            failures.append("changing the level with progress on the board didn't ask first")
        if page.evaluate("() => difficultySelect.value") != level_before:
            failures.append("declining the level change didn't put the level menu back")
        if page.evaluate(SNAPSHOT_JS) != before or page.evaluate("() => window.__pending.length"):
            failures.append("declining the level change still started a new puzzle")

        # Now accept, so a generation starts; then change the level as well.
        page.remove_listener("dialog", on_dialog)
        page.on("dialog", lambda d: d.accept())
        page.click("#newGameBtn")
        page.wait_for_timeout(50)
        page.select_option("#difficulty", "medium")
        page.wait_for_timeout(50)
        if page.evaluate("() => window.__pending.length") != 2:
            failures.append(f"expected 2 puzzle requests, got {page.evaluate('() => window.__pending.length')}")
        built_before = page.evaluate("() => window.__built")

        # The older request finishes first. It must not unlock the board or show its puzzle.
        page.evaluate("async () => { const p = window.__pending.shift(); p.resolve(await window.__realCreate('easy')); }")
        page.wait_for_timeout(100)
        state = page.evaluate("() => ({ generating: puzzleGenerating, inert: board.inert, built: window.__built })")
        if not state["generating"] or not state["inert"]:
            failures.append("the board unlocked when an older puzzle request finished, while a newer one was still being made")
        if state["built"] != built_before:
            failures.append("an older puzzle request's puzzle was shown after a newer request started")

        # Every kind of input while locked must change nothing.
        locked_before = page.evaluate(SNAPSHOT_JS)
        box = page.locator(".cell").nth(40).bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        tile = page.locator(".number-tile").nth(0).bounding_box()
        page.mouse.click(tile["x"] + tile["width"] / 2, tile["y"] + tile["height"] / 2)
        for key in ["1", "5", "9", "ArrowRight", "Enter", "b", "h", "a", "c", "r", "f", "Delete", "Backspace"]:
            page.keyboard.press(key)
        page.evaluate(
            """() => {
                // Programmatic paths too, in case something calls them directly.
                const cell = board.children[40];
                cell.dispatchEvent(new KeyboardEvent('keydown', { key: '7', bubbles: true }));
                onCellClick(cell);
                numberBar.children[6].click();
                document.getElementById('HintBtn').click();
                document.getElementById('autoPencilBtn').click();
                showHint();
                autoFillAllPencils();
            }"""
        )
        page.wait_for_timeout(100)
        if page.evaluate(SNAPSHOT_JS) != locked_before:
            failures.append("input reached the old board while a new puzzle was being made")
        disabled = page.evaluate(
            "() => ['restartBtn','clearNotesBtn','highlightLeastBtn','autoPencilBtn','HintBtn']"
            ".filter(id => !document.getElementById(id).disabled)"
        )
        if disabled:
            failures.append(f"these buttons stayed on while a new puzzle was being made: {disabled}")
        if page.evaluate("() => document.getElementById('newGameBtn').disabled || document.getElementById('difficulty').disabled"):
            failures.append("New Game or the level menu was switched off; they should start a newer puzzle")

        # The newest request finishes: its puzzle is shown and the board unlocks.
        newest = page.evaluate(
            """async () => {
                const p = window.__pending.shift();
                const res = await window.__realCreate('medium');
                p.resolve(res);
                return { diff: p.diff, puzzle: JSON.stringify(res.puzzle) };
            }"""
        )
        page.wait_for_function("() => !puzzleGenerating")
        after = page.evaluate("() => ({ puzzle: JSON.stringify(puzzle), inert: board.inert, busy: board.getAttribute('aria-busy'), built: window.__built })")
        if newest["diff"] != "medium":
            failures.append(f"the newest request was for {newest['diff']}, not the level just chosen")
        if after["puzzle"] != newest["puzzle"]:
            failures.append("the puzzle shown isn't the newest request's puzzle")
        if after["inert"] or after["busy"] != "false":
            failures.append("the board didn't unlock once the newest puzzle was shown")
        if after["built"] != built_before + 1:
            failures.append(f"expected the board to be built once, but it was built {after['built'] - built_before} times")

        browser.close()

    if failures:
        print("FAIL: input can reach the board while a new puzzle is being made:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: the board takes no input while a puzzle is being made, and only the newest puzzle is shown")


if __name__ == "__main__":
    main()
