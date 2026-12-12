"""Regression test: a player who never uses pencil marks and only keeps
tapping Hint gets hints that are all true on the board as they see it.

Reported live on a Hard puzzle: the player tapped Hint over and over
without making any pencil marks, and got "Naked Single: This builds on an
earlier hint" for Row 2, Column 6, whose plain candidates were still 1
and 2. Hint had counted steps it had only shown as if the player had made
them. REQUIREMENTS.md R10: showing a step isn't making it, so every hint
must hold on the board the player sees, and once every step on the board
has been shown, Hint asks the player to make an elimination rather than
acting as if they had.

This test loads the reported board and freshly generated Medium, Hard and
Expert puzzles, clicks the real Hint button 45 times on each with no
pencil marks and without placing anything, and checks every hint against
the plain candidates (the digits not already in the cell's row, column or
box). It also checks that no digit or mark appears, and that the status
never talks about earlier hints.
"""
import sys

from playwright.sync_api import sync_playwright

from _helpers import launch_browser, serve_repo


REPORTED_HARD_BOARD = [
    [0, 0, 5, 3, 0, 0, 9, 0, 0], [0, 6, 3, 7, 0, 0, 0, 0, 0], [0, 0, 1, 0, 0, 5, 3, 0, 8],
    [5, 1, 4, 9, 0, 8, 0, 3, 7], [7, 8, 9, 0, 5, 3, 0, 4, 1], [6, 3, 2, 1, 7, 4, 8, 9, 5],
    [4, 5, 6, 8, 1, 9, 7, 2, 3], [0, 2, 8, 0, 0, 7, 0, 0, 9], [0, 9, 7, 0, 0, 0, 0, 8, 0],
]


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
            """async (reported) => {
                const name = (r, c) => `Row ${r + 1}, Column ${c + 1}`;
                const boards = [];
                {
                    const sol = reported.map(row => row.slice());
                    if (!solveSudoku(sol)) return { error: 'the reported board has no solution' };
                    boards.push({ label: 'reported Hard board', puzzle: reported, solution: sol });
                }
                for (const diff of ['medium', 'hard', 'expert']) {
                    const res = await createNewPuzzleAsync(diff);
                    boards.push({ label: diff, puzzle: res.puzzle, solution: res.solution });
                }
                const problems = [];
                let presses = 0, asks = 0;
                const button = document.getElementById('HintBtn');
                for (const { label, puzzle: p, solution: s } of boards) {
                    puzzle = p.map(row => row.slice());
                    solution = s;
                    buildBoard();
                    seenHintKeys.clear();
                    currentHintState = null;
                    const grid = getCurrentGrid();
                    const plain = getCandidatesGridPure(grid);
                    for (let press = 0; press < 45; press++) {
                        button.click();
                        presses++;
                        const h = lastShownHint;
                        const status = document.getElementById('status').textContent;
                        const where = `${label}, press ${press + 1}`;
                        if (!h) { problems.push(`${where}: no hint`); break; }
                        const at = `${h.method} at ${name(h.r, h.c)}`;
                        if (/builds on|earlier hint|Tier \\d/i.test(status)) problems.push(`${where}: ${at} says ${JSON.stringify(status)}`);
                        if (h.repeated) asks++;
                        if (h.eliminate) {
                            if (!h.eliminate.some(({ r, c, digits }) => digits.some(d => plain[r][c].includes(d)))) problems.push(`${where}: ${at} removes nothing that's on the board`);
                            for (const { r, c, digits } of h.eliminate) {
                                if (digits.includes(s[r][c])) problems.push(`${where}: ${at} removes the answer from ${name(r, c)}`);
                            }
                        } else if (h.method !== 'Direct Reveal') {
                            if (h.val !== s[h.r][h.c]) problems.push(`${where}: ${at} gives ${h.val}, the answer is ${s[h.r][h.c]}`);
                            if (h.method === 'Naked Single' && plain[h.r][h.c].length !== 1) problems.push(`${where}: ${at}, but the cell can still be ${plain[h.r][h.c].join(' or ')}`);
                            if ((h.method === 'Hidden Single' || h.method === 'Cross-Hatching')) {
                                const spots = (h.unitCells || []).filter(q => !grid[q.r][q.c] && plain[q.r][q.c].includes(h.val));
                                if (spots.length !== 1) problems.push(`${where}: ${at}, but ${h.val} has ${spots.length} places in that unit`);
                            }
                        }
                        const now = getCurrentGrid();
                        if (now.some((row, r) => row.some((v, c) => v !== grid[r][c]))) problems.push(`${where}: a digit appeared on the board`);
                        let marked = false;
                        for (let r = 0; r < 9 && !marked; r++) for (let c = 0; c < 9; c++) if (playerPencilMarksAt(r, c).length) { marked = true; break; }
                        if (marked) problems.push(`${where}: pencil marks appeared`);
                        if (problems.length > 8) break;
                    }
                }
                return { problems, presses, asks, r2c6: getCandidatesGridPure(reported)[1][5] };
            }""",
            REPORTED_HARD_BOARD,
        )

        if result.get("error"):
            failures.append(result["error"])
        else:
            failures.extend(result["problems"])
            if result["asks"] == 0:
                failures.append("Hint never asked the player to make a step it had already shown, so that path went untested")
            print(f"  {result['presses']} Hint presses checked; Hint asked for a step to be made {result['asks']} times; "
                  f"Row 2, Column 6 on the reported board can be {result['r2c6']}")

        browser.close()

    if failures:
        print("FAIL: tapping Hint with no pencil marks gave a hint that doesn't hold on the board:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: every hint holds on the plain candidates when the player only taps Hint")


if __name__ == "__main__":
    main()
