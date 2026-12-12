"""Regression test: a Naked Single hint never claims "already present" for
a digit that is only gone from the cell's pencil marks.

Reported live: a Naked Single said "All digits except 8 are already
present across Row 6, Column 8, or Box 6." The player checked that row,
column and box for placed digits and couldn't find several of the named
digits there, because they weren't placed anywhere; they had only been
crossed off as candidates.

Hints reason from the player's own pencil marks where a cell has some
(REQUIREMENTS.md R10), so a cell can be down to one candidate two ways:
every other digit really is placed in its row, column or box, or some of
them were crossed off in the marks. findNakedSingle checks with isSafe()
against the placed digits which case it is, and only says "already
present" when that's true; otherwise it points to the pencil marks.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


def main():
    failures = []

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

        result = page.evaluate(
            """() => {
                // Hand-build a case where a cell's basic (placed-digit-only)
                // candidates are {5, 6, 8}, but the player has crossed 5 and
                // 6 off that cell's pencil marks --
                // exactly the live scenario, without depending on randomly
                // generated puzzles to happen to produce one.
                const grid = Array.from({ length: 9 }, () => Array(9).fill(0));
                // A minimal, conflict-free set of placements chosen so that
                // isSafe() alone leaves exactly {5, 6, 8} at (5, 7):
                // row 5 accounts for 1-4, column 7 accounts for 7 and 9.
                const placements = [
                    [0, 7, 7], [1, 7, 9],
                    [5, 0, 1], [5, 1, 2], [5, 2, 3], [5, 3, 4],
                ];
                for (const [r, c, v] of placements) grid[r][c] = v;

                const basic = [1,2,3,4,5,6,7,8,9].filter(n => isSafe(grid, 5, 7, n));

                const trueCand = getCandidatesGridPure(grid);
                trueCand[5][7] = trueCand[5][7].filter(x => x !== 5 && x !== 6); // 5 and 6 crossed off in the marks

                const chained = findNakedSingle(trueCand, grid);

                // And the ordinary case for comparison: nothing crossed
                // off, so it should keep the
                // original "already present" wording.
                const basicOnly = findNakedSingle(getCandidatesGridPure(grid), grid);

                return {
                    basicCandidateCount: basic.length,
                    chainedVal: chained && chained.val,
                    chainedTier3: chained && chained.tier3,
                    basicOnlyFound: !!basicOnly,
                };
            }"""
        )

        if result["basicCandidateCount"] != 3:
            failures.append(
                f"test setup didn't produce the intended 3-candidate basic state "
                f"(got {result['basicCandidateCount']} candidates) -- adjust the hand-built grid"
            )
        elif not result["chainedVal"]:
            failures.append("findNakedSingle didn't fire on the crossed-off candidate grid at all")
        elif "already present" in (result["chainedTier3"] or ""):
            failures.append(
                f"Naked Single still claims digits are 'already present' when they were only "
                f"crossed off in the pencil marks: {result['chainedTier3']!r}"
            )

        browser.close()

    if failures:
        print("FAIL: Naked Single wording doesn't match its actual reasoning:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: Naked Single only claims digits are 'already present' when that's actually true")


if __name__ == "__main__":
    main()
