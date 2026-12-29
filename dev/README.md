# Only for building the skill

Nothing here is used when a student studies, and nothing here is installed. The skill itself is in `../plugin/skills/from-zero-to-hero`.

- `simulation/` simulated students and the mastery formula they were tested with
- `make_history.py` makes 3 weeks of answers for the sample courses, with the real engine
- `site/` tests of the real pages with the real study server.
  - `node dev/site/check.mjs` every screen in 4 widths and 3 languages, also with names that are much too long, and a student who studies
    in the browser for 10 days and takes every kind of exam, and one who studies in focus blocks, with a clock that jumps. `student`, `screens` or `focus` runs
    only one part (30 to 90 seconds), `screens dark` the screens in dark colours. They can run at the same time
  - `node dev/site/shots.mjs <folder> [language]` pictures of the main screens
  - `python dev/site/harness.py` the study servers for both, with a clock that the test sets
- `browser.mjs` a hidden Chrome or Edge for tests, without extra packages (Node 22 or newer)
- `samples/` makes the files that the students of the three sample courses "send": `python dev/samples/make.py`. Needs Windows with Microsoft Office
- `design.md` how the pages look, and why: nine rules, colours, letters, parts, scenes. Read it before you change `style.css`
- `design/make.py` makes one page that shows all of it with the real code: `python dev/design/make.py <file.html>`. The words around it are in Portuguese
- `make_icons.py` makes `assets/icons.json` from the free Tabler icons, `make_fonts.py` the two font files from the free font Recursive
- `start_test.py` tests if Claude starts the skill alone. It uses some of the Claude budget
- `conversation_test.py` tests the first conversation in 3 languages, with and without files, and the conversation about the
  syllabus: a change, a question instead of a yes, "do everything without asking". It uses some of the Claude budget, too:
  about 0.3 to 0.4 USD for every answer with a lot of work. `--first` tests only the first answer of a case
- `form_test.py` gets the first questions as forms, like an editor, and answers them. About 0.6 USD. `--empty`: a folder without files, only the first form
- `blind_test.py` a fresh Claude session answers the questions of the sample courses without the solutions. About 0.45 USD for a course
  with 225 questions. 2026-12-28, Sonnet: 225, 224 and 224 of 225 the same

Checked by hand on 2026-12-27, because a test would need a minute: PowerPoint waits for the password of an old file, is
stopped after the time limit, and the next file is still read. LibreOffice itself was never tested, only its way through the code.

- `whole_course_test.py` a real Claude session makes a whole course from one page of notes, from the first sentence on. 3 to 4.50 USD a language.
  Then a simulated student: `MASTERY_COURSES='{"en": "C:/folder"}' node dev/site/check.mjs student`. And `blind_test.py <folder>`: it finds what is invented
- `package.py` makes the `.skill` file, for people who do not want the plugin. `../evals/` has requests in the format of the skill tool. Nobody has run them with that tool yet
