"""Regression test: when the next step depends on an elimination, Hint
shows that elimination again and asks the player to make it, and moves on
once they have. It never acts as if a step it only showed had been made.

History. Reported live: "This 'acceptable limitation' means that I can't
finish this puzzle without making a wild guess." Hint kept repeating the
same Naked Triple with no way forward. The first fix remembered every
elimination Hint had shown and reasoned from that hidden grid. That let
Hint move on, but it also let it give hints that only held if the player
had made steps they never made (reported live: a Naked Single in a cell
whose plain candidates were still 1 and 2, after the player had only
tapped Hint). REQUIREMENTS.md R4 and R5 now say: showing a step isn't
making it, and if the next step needs an elimination the player hasn't
made, Hint shows that elimination again and asks them to cross it off.

This test finds a board where the only step is an elimination that
unlocks a different technique, presses the real Hint through all three
levels without making the elimination, and checks that the next press
repeats the same step with the ask to cross it off. Then it fills in the
pencil marks with Auto-Pencil, crosses off what the step names, and checks
that the next press moves on to a different step that holds on the
player's marks.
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
            """async () => {
                // A freshly generated puzzle almost always has an easy
                // "place" technique available immediately, so the
                // interesting elimination-chain dependency only shows up
                // once the easy stuff is already used up. This advances a
                // puzzle by repeatedly placing whatever the *first*
                // fireable "place" technique suggests -- recomputing
                // candidates from scratch each round, exactly the way the
                // real showHint() does (never carrying any accumulated
                // elimination state between rounds, since that's precisely
                // the capability being tested) -- until placement alone
                // can't proceed further. At that point, if the first
                // fireable technique is elimination-only AND is the *only*
                // thing fireable on this from-scratch candidate grid AND
                // applying its own elimination unlocks a genuinely
                // different technique that doesn't fire otherwise, this is
                // the exact dependency the live report hit: old code
                // (recomputing fresh every call, no memory of prior
                // eliminations) has nothing else to fall back to and must
                // repeat the same hint forever; the fix should move on.
                for (let attempt = 0; attempt < 150; attempt++) {
                    const diff = ['medium', 'hard', 'expert'][attempt % 3];
                    const res = await createNewPuzzleAsync(diff);
                    const sol = res.solution;
                    let grid = res.puzzle.map(row => row.slice());

                    for (let round = 0; round < 60; round++) {
                        if (grid.flat().every(v => v !== 0)) break;
                        const candGrid = getCandidatesGridPure(grid);

                        let firstHint = null, firstIdx = -1, firstKind = null;
                        for (let i = 0; i < HINT_CASCADE.length; i++) {
                            const h = HINT_CASCADE[i].fn(grid, candGrid, sol);
                            if (h) { firstHint = h; firstIdx = i; firstKind = HINT_CASCADE[i].kind; break; }
                        }
                        if (!firstHint) break; // stuck even before any elimination logic -- abandon

                        if (firstKind === 'place') {
                            grid[firstHint.r][firstHint.c] = sol[firstHint.r][firstHint.c];
                            continue; // next round recomputes candidates fresh from this new grid
                        }

                        if (!firstHint.eliminate || !firstHint.eliminate.length) break;

                        const updated = candGrid.map(row => row.map(c => c.slice()));
                        firstHint.eliminate.forEach(({ r, c, digits }) => {
                            updated[r][c] = updated[r][c].filter(x => !digits.includes(x));
                        });

                        // Hint i must be the ONLY thing fireable on the raw
                        // grid. If any other technique fires, even one aimed
                        // at the same cell (an XY-Wing whose pivot is the
                        // Naked Triple's first cell, say), the right next
                        // press after level 3 is that unseen step, not a
                        // repeat (R5: easiest step not yet shown), so the
                        // board can't test the repeat.
                        let onlyThingFireable = true;
                        for (let k = 0; k < HINT_CASCADE.length; k++) {
                            if (k === firstIdx) continue;
                            if (HINT_CASCADE[k].fn(grid, candGrid, sol)) {
                                onlyThingFireable = false;
                                break;
                            }
                        }
                        if (!onlyThingFireable) break; // not a clean single-dependency state -- abandon

                        let unlockedIdx = -1;
                        for (let j = 0; j < HINT_CASCADE.length; j++) {
                            if (j === firstIdx) continue;
                            const before = HINT_CASCADE[j].fn(grid, candGrid, sol);
                            const after = HINT_CASCADE[j].fn(grid, updated, sol);
                            if (!before && after) { unlockedIdx = j; break; }
                        }
                        if (unlockedIdx === -1) break; // no dependency here -- abandon this puzzle

                        // Found the target state -- hand this exact
                        // mid-solve board to the real app and drive it with
                        // real Hint presses, never placing a digit,
                        // exactly like the live report (pencil marks
                        // erased by hand, nothing placed).
                        puzzle = grid.map(row => row.slice());
                        solution = sol;
                        buildBoard();

                        showHint();
                        const first = { r: hintTraceTarget.r, c: hintTraceTarget.c };
                        const firstKey = currentHintState;
                        showHint();
                        showHint(); // level 3: shown in full, but not made

                        showHint(); // nothing new on the board: same step, asking to make it
                        const againKey = currentHintState;
                        const againRepeated = !!(lastShownHint && lastShownHint.repeated);
                        const againText = document.getElementById('status').textContent;

                        // The player does what it asks: fill in the marks,
                        // then cross off what the step names.
                        autoFillAllPencils();
                        firstHint.eliminate.forEach(({ r, c, digits }) => {
                            const cell = board.children[r * 9 + c];
                            digits.forEach(n => cell._pencilDigits[n].classList.remove('active'));
                        });
                        showHint();
                        const afterKey = currentHintState;
                        const after = lastShownHint;
                        const marks = [];
                        for (let r = 0; r < 9; r++) {
                            marks.push([]);
                            for (let c = 0; c < 9; c++) marks[r].push(playerPencilMarksAt(r, c));
                        }
                        let holds = true;
                        if (after && !after.eliminate && after.method === 'Naked Single') {
                            holds = marks[after.r][after.c].length === 1;
                        } else if (after && after.eliminate) {
                            holds = after.eliminate.some(({ r, c, digits }) => digits.some(d => marks[r][c].includes(d)));
                        }
                        return {
                            firstMethod: firstHint.method, first, firstKey, againKey, againRepeated, againText,
                            afterKey, afterMethod: after && after.method, holds,
                        };
                    }
                }
                return { error: 'no puzzle found with a chained elimination dependency in 150 attempts' };
            }"""
        )

        if result.get("error"):
            failures.append(result["error"])
        else:
            if result["againKey"] != result["firstKey"] or not result["againRepeated"]:
                failures.append(
                    f"After {result['firstMethod']} was shown but not made, Hint moved on to {result['againKey']} "
                    f"instead of showing it again and asking for it to be made"
                )
            elif "pencil marks first" not in result["againText"]:
                failures.append(f"The repeated step didn't ask the player to make it: {result['againText']!r}")
            if result["afterKey"] == result["firstKey"]:
                failures.append(f"After the player crossed off what {result['firstMethod']} named, Hint still repeated it")
            if not result["holds"]:
                failures.append(f"The next hint ({result['afterMethod']}) doesn't hold on the player's pencil marks")

        browser.close()

    if failures:
        print("FAIL: Hint doesn't handle a step that needs an elimination made first:")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("PASS: Hint repeats an elimination until the player makes it, then moves on")


if __name__ == "__main__":
    main()
