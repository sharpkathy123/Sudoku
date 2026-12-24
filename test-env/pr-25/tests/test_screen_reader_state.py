"""Requirement R8 (REQUIREMENTS.md): a screen reader hears what a sighted
player sees, and every toggle announces its real state, including after a
game is resumed.

Before this was fixed: resuming a game saved with Guard Pencil off left the
button announcing "pressed"; a cell's pencil marks were never announced;
the board was a grid with no rows; and the number pad said "Enter 5" even
in Pencil Mode.

Checks:
1. Every toggle's aria-pressed matches its state after each press, and
   after a reload with Guard Pencil off and Pencil Mode on.
2. The grid has 9 rows (claimed with aria-owns), each claiming its 9 cells,
   and every cell is claimed exactly once.
3. A cell announces its pencil marks, a placed digit, and whether it's
   selected; the number pad says whether a press enters or pencils.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo

READY = (
    "() => document.querySelectorAll('.cell').length === 81 "
    "&& !document.getElementById('status').textContent.includes('Generating')"
)

TOGGLES_JS = """() => ({
    pencil: { state: pencilMode, aria: document.getElementById('pencilToggle').getAttribute('aria-pressed'),
              text: document.getElementById('pencilToggle').textContent },
    guard: { state: guardNotesMode, aria: document.getElementById('guardNotesToggle').getAttribute('aria-pressed'),
             text: document.getElementById('guardNotesToggle').textContent },
})"""


def check_toggles(page, when, failures):
    t = page.evaluate(TOGGLES_JS)
    for name, v in t.items():
        if v["aria"] != ("true" if v["state"] else "false"):
            failures.append(f"{when}: the {name} toggle is {'on' if v['state'] else 'off'} but announces aria-pressed={v['aria']}")
        if ("ON" in v["text"]) != v["state"]:
            failures.append(f"{when}: the {name} toggle's label {v['text']!r} doesn't match its state")


def main():
    failures = []

    with serve_repo() as base_url, sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page()
        page.on("pageerror", lambda e: failures.append(f"page error: {e}"))
        page.goto(f"{base_url}/index.html", wait_until="networkidle")
        page.wait_for_function(READY)
        page.wait_for_timeout(300)

        check_toggles(page, "on load", failures)
        page.click("#guardNotesToggle")
        check_toggles(page, "after turning Guard Pencil off", failures)
        page.click("#pencilToggle")
        check_toggles(page, "after turning Pencil Mode on", failures)

        tiles = page.evaluate("() => [...numberBar.children].map(t => t.getAttribute('aria-label'))")
        if not all(t and t.startswith("Pencil mark") for t in tiles):
            failures.append(f"in Pencil Mode the number pad doesn't say it pencils: {tiles[:3]}")

        # Pencil a mark into an empty cell and check the cell announces it.
        info = page.evaluate(
            """async () => {
                let target = null;
                for (let r = 0; r < 9 && !target; r++) for (let c = 0; c < 9; c++) if (!puzzle[r][c]) { target = [r, c]; break; }
                const [r, c] = target;
                const cell = board.children[r * 9 + c];
                onCellClick(cell);
                const d = solution[r][c];
                numberBar.children[d - 1].click();
                await new Promise(res => setTimeout(res, 50));
                const others = [...board.children].filter(x => x !== cell && x.getAttribute('aria-selected') === 'true').length;
                return { r, c, d, label: cell.getAttribute('aria-label'), selected: cell.getAttribute('aria-selected'), others };
            }"""
        )
        if f"pencil marks {info['d']}" not in (info["label"] or ""):
            failures.append(f"a cell with a pencil mark doesn't announce it: {info['label']!r}")
        if info["selected"] != "true" or info["others"]:
            failures.append(f"the selected cell isn't the only one announced as selected (aria-selected={info['selected']}, others={info['others']})")

        # Reload: Guard Pencil off must come back announced as off.
        page.reload(wait_until="networkidle")
        page.wait_for_function(READY)
        page.wait_for_timeout(300)
        t = page.evaluate(TOGGLES_JS)
        if t["guard"]["state"]:
            failures.append("Guard Pencil came back on after a reload with it off")
        check_toggles(page, "after resuming", failures)
        label = page.evaluate(f"() => board.children[{info['r']} * 9 + {info['c']}].getAttribute('aria-label')")
        if f"pencil marks {info['d']}" not in (label or ""):
            failures.append(f"after resuming, the cell doesn't announce its pencil mark: {label!r}")

        # Place the digit and check the label says so.
        label = page.evaluate(
            f"""async () => {{
                if (pencilMode) document.getElementById('pencilToggle').click();
                const cell = board.children[{info['r']} * 9 + {info['c']}];
                onCellClick(cell);
                numberBar.children[{info['d']} - 1].click();
                await new Promise(res => setTimeout(res, 50));
                return cell.getAttribute('aria-label');
            }}"""
        )
        if f"you entered {info['d']}" not in (label or ""):
            failures.append(f"a placed digit isn't announced: {label!r}")

        # Rows: the grid claims 9 rows, each claims 9 cells, every cell once.
        rows = page.evaluate(
            """() => {
                const problems = [];
                const rowIds = (board.getAttribute('aria-owns') || '').split(/\\s+/).filter(Boolean);
                if (rowIds.length !== 9) problems.push(`grid claims ${rowIds.length} rows`);
                const claimed = new Map();
                rowIds.forEach((id, i) => {
                    const row = document.getElementById(id);
                    if (!row || row.getAttribute('role') !== 'row') { problems.push(`${id} isn't a row`); return; }
                    const cellIds = (row.getAttribute('aria-owns') || '').split(/\\s+/).filter(Boolean);
                    if (cellIds.length !== 9) problems.push(`${id} claims ${cellIds.length} cells`);
                    cellIds.forEach(cid => {
                        const cell = document.getElementById(cid);
                        if (!cell || cell.getAttribute('role') !== 'gridcell') problems.push(`${cid} isn't a cell`);
                        else if (+cell.dataset.row !== i) problems.push(`${cid} is claimed by the wrong row`);
                        claimed.set(cid, (claimed.get(cid) || 0) + 1);
                    });
                });
                const cells = [...board.children];
                if (cells.some(c => claimed.get(c.id) !== 1)) problems.push('some cells are claimed by no row or by two');
                return problems;
            }"""
        )
        failures.extend(f"board rows: {p}" for p in rows)

        browser.close()

    if failures:
        print("FAIL: a screen reader doesn't hear what the board shows:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: toggles, cells, rows and the number pad announce their real state, also after resuming")


if __name__ == "__main__":
    main()
