"""R9: a win gives one festive signal, covers no control, and names a next step.

Before, a win fired confetti, a banner and a board glow at once, and the
banner was fixed over the page where it could cover the controls on a
short screen. Later a panel under the board repeated the message with its
own Play Another Puzzle button, which felt out of place. Now the status
area above the board says the puzzle is complete in festive styling and
points to New Game (N), the board glows once (not at all under reduced
motion), and nothing new appears under the board.

Checked at a phone size and a small phone size, with reduced motion both
on and off:
  - nothing is laid over the page (no canvas, no fixed overlay);
  - every button, the level menu and every number tile is still the top
    element at its own centre, so nothing covers it;
  - the status area says the puzzle is complete, names New Game, and is
    styled as a win, without changing its height;
  - nothing is added under the board;
  - under reduced motion the board's glow doesn't animate;
  - New Game starts a new puzzle without asking to confirm, and the win
    styling goes away.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


CONTROLS = "button, select, #numberBar .number-tile"


def win_by_playing(page):
    empties = page.evaluate(
        """() => {
            const grid = getCurrentGrid();
            const out = [];
            for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++)
                if (grid[r][c] === 0) out.push([r, c, solution[r][c]]);
            return out;
        }"""
    )
    for r, c, digit in empties:
        page.locator(".cell").nth(r * 9 + c).click()
        page.locator("#numberBar .number-tile").nth(digit - 1).click()
    return len(empties)


def check(p, base_url, width, height, reduced, failures):
    tag = f"{width}x{height} reduced-motion={'on' if reduced else 'off'}"
    browser = launch_browser(p)
    page = browser.new_page(viewport={"width": width, "height": height})
    if reduced:
        page.emulate_media(reduced_motion="reduce")
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
    page.on("pageerror", lambda e: failures.append(f"{tag}: page error: {e}"))
    page.goto(f"{base_url}/index.html", wait_until="networkidle")
    page.wait_for_function(
        "() => document.querySelectorAll('.cell').length === 81 "
        "&& !document.getElementById('status').textContent.includes('Generating')"
    )
    page.wait_for_timeout(200)

    if page.evaluate("() => document.getElementById('status').classList.contains('status-win')"):
        failures.append(f"{tag}: the status area is styled as a win before the puzzle is won")
    status_height = page.evaluate("() => document.getElementById('status').getBoundingClientRect().height")
    below_board = page.evaluate(
        """() => { const out = []; let el = board.nextElementSibling;
                  for (; el; el = el.nextElementSibling) if (el.getBoundingClientRect().height > 0) out.push(el.id || el.tagName);
                  return out; }"""
    )

    placed = win_by_playing(page)
    page.wait_for_timeout(700)

    if not page.evaluate("() => gameWon"):
        failures.append(f"{tag}: placing all {placed} digits didn't win the puzzle")
        browser.close()
        return

    win = page.evaluate(
        """() => { const s = document.getElementById('status');
                  return { text: s.textContent, festive: s.classList.contains('status-win'),
                           height: s.getBoundingClientRect().height,
                           title: !!s.querySelector('.win-title') }; }"""
    )
    if "Puzzle complete" not in win["text"] or "New Game" not in win["text"]:
        failures.append(f"{tag}: the status area doesn't say the puzzle is complete and name New Game: {win['text']!r}")
    if not win["festive"] or not win["title"]:
        failures.append(f"{tag}: the win message isn't styled as a win: {win}")
    if abs(win["height"] - status_height) > 0.5:
        failures.append(f"{tag}: the status area changed height on a win ({status_height} -> {win['height']})")
    below_after = page.evaluate(
        """() => { const out = []; let el = board.nextElementSibling;
                  for (; el; el = el.nextElementSibling) if (el.getBoundingClientRect().height > 0) out.push(el.id || el.tagName);
                  return out; }"""
    )
    if below_after != below_board:
        failures.append(f"{tag}: something new appeared under the board on a win: {below_board} -> {below_after}")

    overlays = page.evaluate(
        """() => {
            const out = [];
            document.querySelectorAll('canvas').forEach(c => out.push('canvas#' + c.id));
            document.querySelectorAll('body *').forEach(el => {
                const cs = getComputedStyle(el);
                if ((cs.position === 'fixed' || cs.position === 'sticky') && cs.display !== 'none'
                    && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0) {
                    const r = el.getBoundingClientRect();
                    if (r.width > 1 && r.height > 1) out.push((el.id ? '#' + el.id : el.tagName) + ' is ' + cs.position);
                }
            });
            return out;
        }"""
    )
    if overlays:
        failures.append(f"{tag}: something is laid over the page on a win: {overlays}")

    covered = []
    count = page.locator(CONTROLS).count()
    for i in range(count):
        el = page.locator(CONTROLS).nth(i)
        if not el.is_visible():
            continue
        el.scroll_into_view_if_needed()
        top = el.evaluate(
            """el => {
                const r = el.getBoundingClientRect();
                const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return hit && (hit === el || el.contains(hit)) ? null
                    : (hit ? (hit.id || hit.className || hit.tagName) : 'nothing');
            }"""
        )
        if top is not None:
            name = el.evaluate("el => el.id || el.textContent.trim()")
            covered.append(f"{name} (top element: {top})")
    if covered:
        failures.append(f"{tag}: controls covered after a win: {covered}")

    if reduced:
        anim = page.evaluate(
            """() => {
                board.classList.add('board-win');
                const cs = getComputedStyle(board);
                return parseFloat(cs.animationDuration) || 0;
            }"""
        )
        if anim > 0.01:
            failures.append(f"{tag}: the win glow still animates under reduced motion ({anim}s)")

    page.locator("#newGameBtn").focus()
    page.keyboard.press("Enter")
    page.wait_for_function(
        "() => !puzzleGenerating && !gameWon && getCurrentGrid().flat().includes(0)",
        timeout=30000,
    )
    if dialogs:
        failures.append(f"{tag}: New Game asked to confirm after a win: {dialogs}")
    if page.evaluate("() => document.getElementById('status').classList.contains('status-win')"):
        failures.append(f"{tag}: the win styling stayed on the new puzzle")

    browser.close()


def main():
    failures = []
    with serve_repo() as base_url, sync_playwright() as p:
        for width, height in ((390, 844), (320, 568)):
            for reduced in (False, True):
                check(p, base_url, width, height, reduced, failures)

    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("OK: a win shows one festive message above the board, covers no control, and names New Game")


if __name__ == "__main__":
    main()
