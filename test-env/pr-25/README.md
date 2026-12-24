# 🧩 Mobile-Friendly Sudoku

A clean, responsive Sudoku web application. It plays in any modern web browser, on a computer, tablet or phone, and can also be installed as an app on iOS and Android (see [Adding to Home Screen](#-adding-to-home-screen-offline-play)). Once loaded, it works offline either way. Built with pure HTML, CSS, and vanilla JavaScript—no external dependencies, frameworks, or build steps required. Just two files: `index.html` (the entire game) and `sw.js` (the Service Worker that makes offline play possible — a Service Worker can only be registered from its own file, so this is the one thing that can't live inline).

👉 **[Play Sudoku Live Here](https://sharpkathy123.github.io/Sudoku/)**

---

## ✨ Features

* **📱 Fits Any Screen:** Sizes the board from both the window's width and its height, so the whole board fits on screen in any window, tall or wide, without scrolling, and quick taps never zoom the page. Every button also has a letter shortcut on a keyboard.
* **🌐 Real Offline Support:** A Service Worker (`sw.js`) caches the app after your first visit, so it keeps working with no connection, Airplane Mode included. (It needs one visit online first, like any offline-capable app.)
* **📲 PWA & Home Screen Ready:** Includes web app configuration, black translucent status bar styling, and a canvas-drawn app icon.
* **💾 Automatic Progress Saving:** Saves your filled cells, pencil marks, Guard Pencil setting and difficulty to `localStorage`, so closing or refreshing the app picks up exactly where you left off. A damaged save is replaced with a fresh puzzle instead of a broken board.
* **✅ Only Correct Digits Land:** A wrong digit is refused and its cell turns red for a moment. If a hint is showing, it stays on screen (small messages, such as switching Pencil Mode, never replace a hint); otherwise a plain message names the cell. There's no mistake counter and the board doesn't change.
* **🧰 Gameplay Helpers:**
  * **Pencil Mode (P):** Write small pencil marks instead of final answers.
  * **Auto-Pencil (A):** Fills every empty cell that has no marks with the digits its row, column and box still allow. Cells where you've written your own marks are left alone. It doesn't apply eliminations from earlier hints, so what you see is plain candidates you can check yourself.
  * **Clear Pencil Marks (C):** Erases every pencil mark on the board. Your earlier edits to marks are gone after this, and Auto-Pencil fills plain candidates again.
  * **🛡️ Guard Pencil (G):** Stops you adding a pencil mark that clashes with a placed digit. Whether it's on or off, placing a digit removes that digit from the pencil marks of every cell in its row, column and box.
  * **Highlight Fullest (F):** Highlights the rows, columns, boxes or digits with the fewest empty cells left.
  * **Number Highlighting & Bolding:** Tapping a number highlights it across the board, and completed digits (all nine placed) are bold.
  * **New Game (N) & Restart (R):** Start a new puzzle at the current difficulty, or reset this one to its starting state. New Game, Restart, Clear Pencil Marks and changing the level ask first whenever they would throw away digits or pencil marks you've entered (by tap or by keyboard shortcut; on a finished puzzle there's nothing to lose, so they don't ask). While a new puzzle is being made, the board takes no input.
  * **How to Play (?):** The rules, how rows, columns and boxes are numbered, what every button does, and a glossary of every technique name a hint can use.
  * **Visual Feedback:** Completed rows, columns and boxes glow. When you solve the puzzle, the message area above the board celebrates in bright colours and points to New Game, and the board glows once. Nothing covers the controls, and reduced-motion settings are respected.
* **♿ Accessible:** Every control works by keyboard and has a shortcut. Screen readers hear each cell's digit or pencil marks, whether it's selected, and the real state of Pencil Mode and Guard Pencil. Text meets WCAG AA contrast and every control is at least 24 pixels square.

---

## 💡 How Hints Work

Each press of **Hint (H)** shows one more level for the same step, labeled "Hint 1 of 3" to "Hint 3 of 3":

1. **Level 1** names the technique and where to look, without giving away the cell for scanning techniques.
2. **Level 2** explains why the step works on this board, with the real digit and the rows, columns or boxes involved.
3. **Level 3** gives the move: the digit and cell to place, or the candidates to remove.

Each level narrows things down, and the answer shows only at level 3. Until then the board shades only the row, column or box to search (and a pattern's own cells), and leaves the cell to fill unselected; at level 3 it selects and outlines that cell so you can type the digit. A Direct Reveal names its cell from the start, and a Pencil Mark Check at level 2, so the board marks the cell from then on. After a step has been shown in full, the next press moves on to the next easiest step instead of repeating it. If you type a wrong number first, Hint stays on the same step and shows it in full again.

**Hints hold on what you can see.** A hint reasons from your own pencil marks in cells where you have some, and from the plain candidates (what Auto-Pencil would fill in) in cells where you don't. Turning Auto-Pencil on doesn't change or remove a correct hint. Hint never asks you to remove a candidate that's already gone from your marks.

**Showing a step isn't making it.** Hint never assumes you made a step just because it showed it to you. A removal counts only once it's gone from your own pencil marks.

* **When a step needs making first:** If you've seen every step your board shows and the next one needs a candidate crossed off, Hint shows that step again and tells you what to cross off (Auto-Pencil can fill the marks in first). Once you've crossed it off, the next press moves on.
* **Pencil Mark Check:** If your marks in a cell have lost that cell's real answer, Hint points that out first instead of reasoning from those marks.
* **Easiest first:** Techniques are tried in the order a person would use them, with the same list the difficulty rater uses:
  1. **Full House**, **Cross-Hatching / Hidden Single** and **Naked Single**
  2. **Naked Pair**, **Pointing Pair/Triple**, **Claiming Pair/Triple** (box-line reduction), **Naked Triple** and **X-Wing**
  3. **XY-Wing**, **XYZ-Wing**, **Unique Rectangle (Type 1)** and **Swordfish**
  4. **Direct Reveal** (just giving one cell's answer), used only when no technique applies.

---

## 📊 Difficulty Levels

Every puzzle has exactly one solution, and each level is checked against the hint engine before it's served, not only by how many digits are given.

* **Easy:** Solvable with Full House, Cross-Hatching / Hidden Single and Naked Single alone. New players start here.
* **Medium / Hard:** Each needs at least one technique from its own group (group 2 or 3 above), so a harder label never hides an easier puzzle.
* **Expert:** Resists every technique above, so Direct Reveal is the only hint that helps at some point.

`REQUIREMENTS.md` explains how this is checked, including the rare case where the generator can't find a perfectly calibrated puzzle in time and serves its closest match.

---

## 📱 Adding to Home Screen (Offline Play)

For the best experience, install the app directly to your device's Home Screen.

*Note: Open the app once while connected to Wi-Fi or data after installing so the Service Worker can cache the game for offline use. After that first visit, it works fully offline — Airplane Mode included.*

### 🍏 iPhone / iPad (Safari)
1. Open [https://sharpkathy123.github.io/Sudoku/](https://sharpkathy123.github.io/Sudoku/) in **Safari**.
2. Tap the **Share** button (the square with an arrow pointing up).
3. Scroll down and tap **Add to Home Screen**.
4. Launch the app from your Home Screen.

### 🤖 Android (Chrome / Edge)
1. Open [https://sharpkathy123.github.io/Sudoku/](https://sharpkathy123.github.io/Sudoku/) in **Google Chrome**.
2. Tap the **Three Dots (⋮)** menu in the top-right corner.
3. Tap **Add to Home screen** (or **Install app**).
4. Confirm by tapping **Add**.
5. Launch the app from your app drawer or Home Screen.

---

## 🛠️ Installation & Deployment

The game is two static files (`index.html` and `sw.js`), with no build step and no server-side code. It runs on any static host.

### Running Locally
Serve the folder with any static file server (for example `python3 -m http.server`) and open it in a browser. Opening `index.html` directly from a `file://` address still works for playing, but offline caching only turns on when the page is served over http(s), `localhost` included.

### Deployment
`.github/workflows/deploy.yml` publishes `main` to GitHub Pages on every push. Each pull request to `main` also gets a preview at `test-env/pr-<number>/`, and a bot comments the link on the pull request.

---

## 📋 Requirements

[`REQUIREMENTS.md`](REQUIREMENTS.md) is the source of truth for what the game must do. Part 1 states nine requirements, each a broad principle (for example, "every hint is true, and true on the board the player sees"), with the tests that check it and whether it's met today. Part 2 keeps the history of how each problem was found and fixed.

---

## 🧪 Tests

### In-page tests
Open **https://sharpkathy123.github.io/Sudoku/index.html?test** in a browser tab. An installed copy of the app has no address bar, so it can't be given the `?test` address. To test a pull request's test copy, add `index.html?test` to its address, for example https://sharpkathy123.github.io/Sudoku/test-env/pr-22/index.html?test. On your own computer, serve the folder as above and open `index.html?test`.

The page plays normally and also runs its own suite, printing pass or fail for each test in an overlay and the browser console. Nothing needs installing, and a game you have saved in that browser is put back afterwards.

**What it runs:** the 29 tests built into `index.html`, which call the game's own functions directly. They cover:
* **Puzzles:** every puzzle has exactly one solution that matches its answer key, meets its level, and answer keys vary from game to game.
* **Saving:** a game saves and resumes, and a damaged or impossible save is thrown away instead of loaded.
* **Hints:** every hint is true on the board you see, the easiest step comes first, each level has the right wording, and the answer waits for level 3. Whole puzzles are played to the end with Hint alone, by players who use pencil marks in different ways.

**Why it's limited:** because it runs inside the page by calling functions, it can't act like a player. It can't tap or type, follow where keyboard focus goes, measure the layout at different window sizes, reload the page or go offline. The browser tests below check all of that. They need Python and Playwright, so they run in the GitHub check rather than in the browser you play in.

### Browser tests
The Python scripts in `tests/` drive the real page with Playwright: taps, keys, reloads, layout and offline mode. To run them yourself:

```
pip install playwright
playwright install chromium
for t in tests/test_*.py; do python3 "$t"; done
```

Each script prints `PASS: ...` or `FAIL: ...`. See [`tests/README.md`](tests/README.md) for what each one covers.

### GitHub check
`.github/workflows/browser-tests.yml` runs every browser test on each pull request (to any branch) and on each push to `main`. The run's summary page lists each test as pass or fail, and the check fails if any test fails.

---

## 🧰 Built With

* **HTML5** (Embedded Web App Manifest, Service Worker)
* **CSS3** (CSS Grid, Custom Variables, Fluid Typography/Scaling)
* **Vanilla JavaScript** (ES6+, logical solver and puzzle generator)
* **Python + Playwright** for the browser tests only (not needed to play)
