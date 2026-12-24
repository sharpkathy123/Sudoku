# Working in this repo

## Fix problems at the root

Every problem gets fixed at the highest level that covers it, never as a
patch on one symptom.

1. **Name the class.** Before changing code, say what general kind of
   problem this is, for example "a small message wipes the hint off the
   screen", not "the Pencil Mode message wipes the hint".
2. **Fix the class with one principle.** Change the shared code path or rule
   so the whole class can't happen, instead of adding a special case for
   the instance that was reported.
3. **Sweep for other instances.** Search the code for every other place the
   same class can show up, and cover them with the same fix.
4. **Enforce it.** Add or strengthen a test (in-page at `index.html?test`,
   or a browser test in `tests/`) that fails for any instance of the class,
   not only the one reported.
5. **Keep the requirements broad.** In `REQUIREMENTS.md`, find the
   requirement the problem breaks and strengthen it. Add a new requirement
   only when none covers it, and word it as a principle, not as one bug.

When several reports come in, group them by shared cause first, then fix
each cause once.
