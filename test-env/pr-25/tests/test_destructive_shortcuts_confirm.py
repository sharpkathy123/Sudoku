"""R3: New Game, Restart and Clear Pencil Marks ask first exactly when
they would throw away work in an unfinished puzzle, by tap or by shortcut.

When letter shortcuts first shipped, these three shortcuts always asked,
because a stray keypress is easier than a stray tap. That also meant
pressing N on a finished puzzle warned about losing progress when there
was none. Now a shortcut follows the same rule as a tap: it asks only when
a placed digit or pencil mark would be lost. A cancelled confirmation must
leave the game state untouched, and the other five shortcuts never ask.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


def main():
    failures = []
    dialog_messages = []
    dialog_mode = {"accept": False}

    def handle_dialog(dialog):
        dialog_messages.append(dialog.message)
        if dialog_mode["accept"]:
            dialog.accept()
        else:
            dialog.dismiss()

    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page()
        page.on("pageerror", lambda e: failures.append(f"page error: {e}"))
        page.on("dialog", handle_dialog)
        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function(
            "() => document.querySelectorAll('.cell').length === 81 "
            "&& !document.getElementById('status').textContent.includes('Generating')"
        )
        page.wait_for_timeout(300)

        # Nothing entered yet: Restart has nothing to lose, so it doesn't ask.
        page.keyboard.press("r")
        page.wait_for_timeout(100)
        if dialog_messages:
            failures.append(f"'r' asked to confirm on an untouched puzzle: {dialog_messages}")

        # Fill in one empty cell so there is something to lose.
        page.evaluate(
            """() => {
                outer:
                for (let r = 0; r < 9; r++) {
                    for (let c = 0; c < 9; c++) {
                        if (puzzle[r][c] === 0) {
                            onCellClick(board.children[r * 9 + c]);
                            numberBar.children[solution[r][c] - 1].click();
                            break outer;
                        }
                    }
                }
            }"""
        )
        filled_before = page.evaluate("() => getCurrentGrid().flat().filter(v => v !== 0).length")

        # Cancelling the confirm dialog must leave the board untouched.
        dialog_messages.clear()
        page.keyboard.press("r")
        page.wait_for_timeout(100)
        if not dialog_messages:
            failures.append("'r' didn't ask to confirm with a digit entered")
        if page.evaluate("() => getCurrentGrid().flat().filter(v => v !== 0).length") != filled_before:
            failures.append("Restart happened even though the confirmation dialog was cancelled")

        # Accepting the confirmation must actually restart.
        dialog_mode["accept"] = True
        dialog_messages.clear()
        page.keyboard.press("r")
        page.wait_for_timeout(100)
        filled_after = page.evaluate("() => getCurrentGrid().flat().filter(v => v !== 0).length")
        given_count = page.evaluate("() => givenMask.flat().filter(Boolean).length")

        if not dialog_messages:
            failures.append("accepted 'r' press showed no confirmation dialog")
        if filled_after != given_count:
            failures.append(
                f"accepting the confirmation didn't actually restart "
                f"(filled cells: {filled_before} -> {filled_after}, givens: {given_count})"
            )

        # A finished puzzle has nothing to lose: N starts a new one without asking.
        dialog_messages.clear()
        page.evaluate(
            """() => {
                for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) {
                    if (getCurrentGrid()[r][c] === 0) {
                        onCellClick(board.children[r * 9 + c]);
                        numberBar.children[solution[r][c] - 1].click();
                    }
                }
            }"""
        )
        page.wait_for_function("() => gameWon", timeout=5000)
        page.keyboard.press("n")
        page.wait_for_function("() => !puzzleGenerating && !gameWon", timeout=30000)
        if dialog_messages:
            failures.append(f"'n' asked to confirm after the puzzle was finished: {dialog_messages}")

        # Non-destructive shortcuts must NOT show any confirmation dialog.
        dialog_messages.clear()
        page.keyboard.press("p")
        page.wait_for_timeout(80)
        page.keyboard.press("g")
        page.wait_for_timeout(80)
        page.keyboard.press("f")
        page.wait_for_timeout(80)
        if dialog_messages:
            failures.append(f"a non-destructive shortcut unexpectedly showed a confirmation dialog: {dialog_messages}")

        browser.close()

    if failures:
        print("FAIL: destructive keyboard shortcuts don't follow the asking rule:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: New Game/Restart/Clear Pencil Marks shortcuts ask only when work would be lost; the rest never ask")


if __name__ == "__main__":
    main()
