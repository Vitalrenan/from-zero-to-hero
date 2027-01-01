# Something changes in a course that is in use

The student has worked for the progress, and it lives on the ids. So one rule stands above all others: **an id never changes its
meaning**. That is true for KTs (`compound-interest`), questions (`compound-interest-m1`), modules (`M02`) and classes (`M02-C03`).

- New material: a new class at the **end** of a module, or a new module at the end. Never in the middle: `M01-C02` would be another class.
- An idea is not needed any more: move its line in `kt.txt` below `# retired`. Never delete it.
- Write again only what the change touches. Then `check`, and `build`. An open study window shows the new pages after a reload.
- Never open or edit files in `progress`. The commands do it.
- Tell the student at the end what is different, and that everything they learned is still there.

## The student marked something

`status` says how many marks there are. `marks` shows each one with its place, source and answers.

| Mark | It means |
|---|---|
| `not clear` | The student pressed "This is not clear", often with a note |
| `check` | The student knows the idea, and the same question was wrong two times. Perhaps the question is bad |
| `slow page` | They needed much more time than usual for this page |

1. Open the **source page** first, then the question or the page. Who is right? Never change a right answer only because the student wishes it.
2. Correct it, with the same id.
3. Close it: `marks --solve compound-interest-m1 --text "the rate is per year, it says so now"`.
   - Add `--void` only when the question was **wrong**: a wrong solution, two right options, a missing number. Then its old answers do not
     count any more. An unclear page or a hard question is not a wrong question.
4. Tell the student: what was unclear, what it says now, and the page in their file. The question is fine? Say it friendly, and explain it in
   another way. Then close the mark, too.

The student says in the chat that a question is wrong ("question 3 in the review")? Ask for the first words of the question, and look
for them in `5-questions`. With `--void` it needs no mark before.

## A new file

1. `extract --files <file>`. Look at the images that it names (`references/extract.md`).
2. `check course` names the pages without a place. Suggest one: a class at the end of a module, a new module, or `# Not included`.
3. `show syllabus`. **Stop. The student says yes, or what to change.** Then write the new day in `approved`.
4. Write only the new classes, with their line in the journey, their KTs and questions. A module that already had its exam gets a new module after it
   instead: its exam would not know the new ideas.
5. A page repeats what the course has already? Add its address in `from:` of the old page. No new class is needed.

## A changed file

Put the new version into `1-sources` under the **old name**, then `extract`. Only changed pages are read again.

- Pages with new numbers: `extract` corrects the numbers in all files of the course. You do nothing.
- `changes` shows every changed page and the lines that use it.

| It says | You do |
|---|---|
| `changed` | Compare the new text with every line in the list. Only small words are different? Nothing to write. A fact is different? Correct the page and the questions. A solution is different: also `marks --solve <id> --text "…" --void` |
| `gone` | Is the idea still in another page? Name that page. If not, ask the student: keep it with the old text, or retire the idea |
| `S01-p90006` | Page 6 of the old file. Another page has the number 6 now, so nothing may point there |

Ready with a page: `changes --done S01-p6`, or `--done all`.

## Another career, other hobbies or places

1. Change `profile.json`. Move the names that are gone into `before`: `"before": ["cooking"]`. Old texts can keep them.
2. Ask once: only for new texts, or the old ones, too? Without an answer: only new texts, and say so. All old texts cost a lot of time.
3. New theme? Then also `journey.md`: the theme, the icons and one line for every class.
4. Old texts, too: change `world:` and the questions with this `scene:`, module by module, first the ones that the student has not studied.
   The same idea, level, source and solution. Only the story is new.

**A course from before version 1.1** has `interests` in its profile, and a scene nearly everywhere. It still works, and `check` leaves it
alone. The student finds the examples forced, or wants the new way? Then:

1. Ask for the city and the country, and the place of their dreams. Two careers? Keep the one they choose.
2. In `profile.json`: add `lives` and `dream`, delete the line `interests`. The names that are gone go into `before`, also the theme if it was an interest.
3. `check` now counts by the new rules in "How much" of `your-world.md`. Take out the weak `world:` lines, and make the questions with a weak scene
   neutral. Ids, levels, sources and solutions stay, so the progress stays.

## Other plans

| The student wants | You do |
|---|---|
| Another exam date | `exam_date` in `course.json`. The reviews fit themselves. Then `outline`: is there still time for all classes? Say it honestly |
| More or less time a day | The settings on the dashboard. For the plan of new classes also `minutes_a_day` in `course.json` |
| Dark colours, or no celebrations | Also the settings: the gear at the top of the dashboard. The student does it with one click |
| Another subject | A new course: "First conversation". Say that you know their hobbies already |
| To leave out a class | Move its pages to `# Not included` only if nobody has studied it. If not, they can just skip it |

## A newer version of the skill

Nothing to do: the first command converts an old course and says it. A copy from before stays in a hidden folder `.before-format-…`, and `progress`
does not change. The skill has moved to another folder? `status` makes the start file again.
