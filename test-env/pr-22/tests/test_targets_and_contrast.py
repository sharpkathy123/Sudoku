"""Requirement R8 (REQUIREMENTS.md): everyone can play, including on the
narrowest phones and with low vision.

1. Touch targets: on a 320 by 568 screen, every button, the level menu,
   every number tile and every cell is at least 24 by 24 CSS pixels
   (WCAG 2.2 success criterion 2.5.8, level AA).
2. Text contrast: every piece of text the player reads (status, buttons,
   level menu, number tiles, digits, pencil marks in every cell highlight,
   footer and build stamp) is at least 4.5:1 against what's behind it, or
   3:1 for large text (WCAG 1.4.3). Before the fix, pencil marks were
   3.4:1 on the violet hint fill and the build stamp was 2.5:1.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

READY = (
    "() => document.querySelectorAll('.cell').length === 81 "
    "&& !document.getElementById('status').textContent.includes('Generating')"
)

CONTRAST_JS = r"""
() => {
    const parse = s => {
        const m = s.match(/rgba?\(([^)]+)\)/);
        if (!m) return null;
        const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
        return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
    };
    const blend = (top, under, a) => ({ r: top.r * a + under.r * (1 - a), g: top.g * a + under.g * (1 - a), b: top.b * a + under.b * (1 - a), a: 1 });
    const lum = c => {
        const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
        return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
    };
    const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
    // The page's own background is a light gradient; use its darkest stop.
    const PAGE = { r: 0xe1, g: 0xe5, b: 0xee, a: 1 };
    const backgroundOf = el => {
        const layers = [];
        for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
            const bg = parse(getComputedStyle(n).backgroundColor);
            if (bg && bg.a > 0) { layers.push(bg); if (bg.a >= 1) break; }
        }
        let c = PAGE;
        for (let i = layers.length - 1; i >= 0; i--) c = blend(layers[i], c, layers[i].a);
        return c;
    };
    const opacityOf = el => { let o = 1; for (let n = el; n && n.nodeType === 1; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
    const check = (el, what) => {
        const cs = getComputedStyle(el);
        const bg = backgroundOf(el);
        let fg = parse(cs.color);
        fg = blend(fg, bg, fg.a * opacityOf(el));
        const size = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700;
        const need = (size >= 24 || (bold && size >= 18.66)) ? 3 : 4.5;
        const got = ratio(fg, bg);
        return got + 0.01 < need ? `${what}: ${got.toFixed(2)}:1, needs ${need}:1 (${cs.color} on rgb(${bg.r|0},${bg.g|0},${bg.b|0}))` : null;
    };
    const problems = [];
    const visible = el => el.offsetParent !== null && !el.disabled && el.textContent.trim();
    document.querySelectorAll('button, select, .number-tile, #status .status-msg, #status, #buildInfo, footer a, h1').forEach(el => {
        if (visible(el)) { const p = check(el, el.id || el.className || el.tagName); if (p) problems.push(p); }
    });
    // Digits: a given, and an entered one.
    const cells = [...board.children];
    const given = cells.find(c => c.classList.contains('given'));
    if (given) { const p = check(given.querySelector('.cell-value'), 'given digit'); if (p) problems.push(p); }
    // Pencil marks in an empty cell under every highlight the board uses.
    const empty = cells.find(c => !c.classList.contains('given') && !c.querySelector('.cell-value').textContent.trim());
    if (empty) {
        const digit = empty._pencilDigits[5];
        digit.classList.add('active');
        for (const cls of ['', 'hint-unit', 'highlight-number', 'highlight-least', 'hint-trace', 'wrong']) {
            if (cls) empty.classList.add(cls);
            for (const pencilCls of ['', 'highlight-number-pencil']) {
                if (pencilCls) digit.classList.add(pencilCls);
                const p = check(digit, `pencil mark${pencilCls ? ' (same number)' : ''} on ${cls || 'plain'} cell`);
                if (p) problems.push(p);
                if (pencilCls) digit.classList.remove(pencilCls);
            }
            if (cls) empty.classList.remove(cls);
        }
        digit.classList.remove('active');
        const value = empty.querySelector('.cell-value');
        value.textContent = '7';
        for (const cls of ['', 'hint-unit', 'highlight-number', 'highlight-least', 'hint-trace', 'wrong']) {
            if (cls) empty.classList.add(cls);
            const p = check(value, `entered digit on ${cls || 'plain'} cell`);
            if (p) problems.push(p);
            if (cls) empty.classList.remove(cls);
        }
        value.textContent = '';
    }
    return problems;
}
"""

TARGETS_JS = """() => {
    const small = [];
    document.querySelectorAll('button, select, .number-tile, .cell').forEach(el => {
        if (el.offsetParent === null) return;
        const b = el.getBoundingClientRect();
        if (b.width < 24 || b.height < 24) small.push(`${el.id || el.className}: ${b.width.toFixed(0)} by ${b.height.toFixed(0)}`);
    });
    return small;
}"""


def main():
    failures = []

    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        for width, height in [(320, 568), (390, 844), (1024, 768)]:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("pageerror", lambda e: failures.append(f"page error: {e}"))
            page.goto(f"{base_url}/index.html", wait_until="networkidle")
            page.wait_for_function(READY)
            page.wait_for_timeout(400)
            for s in page.evaluate(TARGETS_JS):
                failures.append(f"{width}px wide: target smaller than 24 by 24: {s}")
            if width == 390:
                # Measure settled colors, not a frame of a fade.
                page.add_style_tag(content="*, *::before, *::after { transition: none !important; animation: none !important; }")
                page.wait_for_timeout(100)
                for s in page.evaluate(CONTRAST_JS):
                    failures.append(f"contrast: {s}")
            page.close()
        browser.close()

    if failures:
        print("FAIL: some targets are too small or some text is too faint:")
        for f in failures[:30]:
            print("  -", f)
        sys.exit(1)

    print("PASS: every target is at least 24 by 24 at 320px, and all text meets WCAG AA contrast")


if __name__ == "__main__":
    main()
