"""R6 and R8: How to Play opens by tap, button and keyboard, works without a
mouse, and explains every technique name a hint can use.

Checks, at a small phone size and a desktop size:
  - the How to Play button is tab-reachable and says it opens a dialog;
  - tapping it opens a modal dialog with a heading, and focus moves into it;
  - the glossary lists every technique name a hint can show;
  - while it's open, letter shortcuts don't reach the board behind it;
  - Escape closes it and focus goes back where it was (the button, or the
    board cell when it was opened with "?" from the board);
  - the Close button closes it;
  - the dialog fits the screen and its text meets 4.5:1 contrast.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


TECHNIQUES = [
    "Full House", "Cross-Hatching", "Hidden Single", "Naked Single", "Pencil Mark Check",
    "Naked Pair", "Naked Triple", "Pointing Pair", "Pointing Triple", "Claiming Pair",
    "Claiming Triple", "X-Wing", "Swordfish", "XY-Wing", "XYZ-Wing", "Unique Rectangle",
    "Direct Reveal",
]


def luminance(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def parse_rgb(css):
    nums = css[css.index("(") + 1:css.index(")")].split(",")
    return tuple(float(n) for n in nums[:3])


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check(p, base_url, width, height, failures):
    tag = f"{width}x{height}"
    browser = launch_browser(p)
    page = browser.new_page(viewport={"width": width, "height": height})
    page.on("pageerror", lambda e: failures.append(f"{tag}: page error: {e}"))
    page.goto(f"{base_url}/index.html", wait_until="networkidle")
    page.wait_for_function(
        "() => document.querySelectorAll('.cell').length === 81 "
        "&& !document.getElementById('status').textContent.includes('Generating')"
    )
    page.wait_for_timeout(200)

    btn = page.evaluate(
        """() => {
            const b = document.getElementById('howToPlayBtn');
            return b && { tabindex: b.getAttribute('tabindex'), popup: b.getAttribute('aria-haspopup'),
                          text: b.textContent };
        }"""
    )
    if not btn:
        failures.append(f"{tag}: there's no How to Play button")
        browser.close()
        return
    if btn["tabindex"] != "0" or btn["popup"] != "dialog":
        failures.append(f"{tag}: How to Play isn't marked as a tab-reachable button that opens a dialog: {btn}")

    # Tap opens it, focus moves in.
    page.locator("#howToPlayBtn").click()
    page.wait_for_timeout(100)
    state = page.evaluate(
        """() => {
            const d = document.getElementById('howToPlay');
            const title = document.getElementById(d.getAttribute('aria-labelledby') || '');
            return { open: d.open, modal: d.matches(':modal'), focusInside: d.contains(document.activeElement),
                     title: title ? title.textContent : null,
                     terms: [...d.querySelectorAll('#techniqueGlossary dt')].map(x => x.textContent),
                     rect: d.getBoundingClientRect().toJSON(),
                     overflowX: document.documentElement.scrollWidth > window.innerWidth };
        }"""
    )
    if not (state["open"] and state["modal"]):
        failures.append(f"{tag}: tapping How to Play didn't open a modal dialog: {state}")
    if not state["focusInside"]:
        failures.append(f"{tag}: focus didn't move into How to Play when it opened")
    if state["title"] != "How to Play":
        failures.append(f"{tag}: the dialog isn't labelled by its heading: {state['title']!r}")
    missing = [t for t in TECHNIQUES if t not in state["terms"]]
    if missing:
        failures.append(f"{tag}: the glossary is missing {missing}")
    r = state["rect"]
    if r["left"] < 0 or r["right"] > width or r["top"] < 0 or r["bottom"] > height or state["overflowX"]:
        failures.append(f"{tag}: How to Play doesn't fit the screen: {r}")

    low = page.evaluate(
        """() => {
            const d = document.getElementById('howToPlay');
            const bg = getComputedStyle(d).backgroundColor;
            return [...d.querySelectorAll('p, li, dt, dd, h2, h3')].map(el => [el.tagName, getComputedStyle(el).color, bg]);
        }"""
    )
    for tagname, fg, bg in low:
        ratio = contrast(parse_rgb(fg), parse_rgb(bg))
        if ratio < 4.5:
            failures.append(f"{tag}: How to Play {tagname} text is {ratio:.2f}:1, below 4.5:1")
            break

    # Shortcuts don't reach the board behind it.
    page.evaluate("() => setStatusText('')")
    page.keyboard.press("h")
    page.wait_for_timeout(150)
    if "Hint" in page.evaluate("() => document.getElementById('status').textContent"):
        failures.append(f"{tag}: pressing H with How to Play open showed a hint behind it")

    # Escape closes and focus goes back to the button.
    page.keyboard.press("Escape")
    page.wait_for_timeout(100)
    after = page.evaluate("() => [document.getElementById('howToPlay').open, document.activeElement && document.activeElement.id]")
    if after[0]:
        failures.append(f"{tag}: Escape didn't close How to Play")
    if after[1] != "howToPlayBtn":
        failures.append(f"{tag}: after Escape focus went to {after[1]!r}, not back to How to Play")

    # "?" from the board opens it; Close closes it and focus returns to the cell.
    page.keyboard.press("b")
    page.wait_for_timeout(80)
    cell_id = page.evaluate("() => document.activeElement && document.activeElement.id")
    page.keyboard.press("?")
    page.wait_for_timeout(100)
    if not page.evaluate("() => document.getElementById('howToPlay').open"):
        failures.append(f"{tag}: '?' didn't open How to Play")
    else:
        page.locator("#howToPlayClose").click()
        page.wait_for_timeout(100)
        back = page.evaluate("() => [document.getElementById('howToPlay').open, document.activeElement && document.activeElement.id]")
        if back[0]:
            failures.append(f"{tag}: Close didn't close How to Play")
        if back[1] != cell_id:
            failures.append(f"{tag}: after Close focus went to {back[1]!r}, not back to the board cell {cell_id!r}")

    browser.close()


def main():
    failures = []
    with serve_repo() as base_url, sync_playwright() as p:
        for width, height in ((320, 568), (1024, 768)):
            check(p, base_url, width, height, failures)
    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("PASS: How to Play opens by tap and '?', traps and returns focus, and explains every technique")


if __name__ == "__main__":
    main()
