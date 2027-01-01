# Changes

## Not released yet

- The skill never installs Python packages, and Claude is told not to. It says which package is missing and what it is for, and you install it yourself. The README
  shows how, in the new part "Python packages". Text files need no package

## 1.3.2

- Modules, classes and exams are called Module, Class and Exam again, in every course. Names from a hobby ("Menu", "Recipe") confused students. Career,
  hobbies and places stay in the icons, the goal and some examples. Old courses need no change: their names are no longer shown
- Pages of a class explain first what something is and what it is for. Every bullet is a whole sentence. A page may have 85 words, before it was 45

## 1.3.1

- Install the standalone skill for Claude Code through skills.sh. See the README for install, update and removal commands.
- When you select a whole study folder, the skill skips `.agents` and `.claude` folders so its own instructions stay out of your course.
- Standalone installations include the MIT license.

## 1.3.0

- Focus blocks of 5, 7 or 12 minutes. The dashboard asks how long you can study now without interruptions, remembers the last choice, and shows what
  probably fits, from your own pace. The goal of the day stays the same: the blocks fill it, and the dashboard shows what is left
- During a block a class and the review show the time that is left. It can be hidden. Confetti and other messages wait until the end
- An interruption is no study time. After a longer one the page asks: go on with the rest, or start another block? A window that was closed opens at the same
  question, with the same time
- When the time is over nothing is sent for you. You finish the open question, and this extra time stands apart. Then a page shows the minutes, the longest time
  without a pause, where you stopped, and what comes back and why. It offers a break of 1, 2 or 3 minutes, and then the next block. Nothing starts by itself
- An exam has its own time: a block stands still there
- The minutes of study count a question without an answer in an exam with the time that you really needed, and only once
- The gym, a new page (Gimnasio, Academia). Here you train what you got wrong in a class, a review or an exam, what you have not seen for days, the weak base
  under an error, and what you read in a hurry. At most 5 concepts a day. First a question without help. After an error you see the page of the class again,
  with your answer and the right one beside it, and then you practise. The dashboard, the end of a review, the result of an exam and the window of every
  concept lead there
- The forgetting curve of every concept, after Ebbinghaus: how likely you still know it, what every answer did to it, how it will fall without a review, and
  when it comes back
- The proficiency is measured better. After an error it was too low. Now it is the chance that you know a concept today, without help, and it learns from you:
  it compares what it expected with your real answers. The gym shows how many concepts are there today, with the limits of this estimate. What counts as
  mastered is as strict as before
- Practice that fits you. After an answer one sentence says what would help now, and a button opens one more question of the right level: easy, medium after one
  right answer, hard after two different medium ones, and back to the page after an error. It never takes a question away from the review of today or from an
  exam, and it does not count as a mastered day
- The next review has a reason: a first review, you were wrong, or before you forget. It comes when about 80% is still there, and it is open the whole study
  day. What does not fit into the goal of the day waits for the next one
- Two new drawings: an illustration in steps, with back, all steps and larger letters, and a decision with its paths. A wrong option can have its own drawing
  that shows this error
- A page that was read very fast or very slowly gets one question that shows what stayed. Only active minutes count, and to read needs no hand: the clock
  goes on without mouse and keyboard as long as the page needs. After a very long time one quiet line asks if you were reading
- On a phone the confetti does not make a page wider for a moment any more
- A drawing in steps leaves nothing out: the green button shows the next step first. On a large window all steps stand beside each other
- Courses from before get all this at their next start. `progress` has four new files: `blocks.jsonl`, `open-block.json`, `activity.json` and `activity.jsonl`

## 1.2.3

- Formulas: a bracket is as tall as what stands in it. Before, the brackets of f'(a) grew with the fraction beside them
- The chart of the progress: dates and numbers never lie on each other, on a phone, after many weeks and with many mastered concepts, too
- PDF files that Chrome printed with the font Cambria: "contínua" is one word again. Before, the reader made "contín" and "í ua" of it
- Two options may differ only in a capital: F(b) and f(b), CO and Co. Before, `check` called them the same option
- Questions without the line `# KT` above them get a message with the line that is missing. Before, every command stopped with a Python error

## 1.2.2

- An icon, and a README in the plugin that says everything it does and saves on the computer. The skill itself is the same

## 1.2.1

- The skill has a new name, From Zero to Hero. Before: Mastery Anything
- The skill is a plugin now, in its own repository, with a marketplace of one. The skill itself is in `plugin/skills/from-zero-to-hero`
- `Start studying` works after an update of the plugin, too: it looks for the newest version by itself

## 1.2.0

- A new look for every page, a living notebook: paper, ink, a yellow marker, and blocks that grow. It learned from the site Designed to Scale and copies
  nothing. `dev/design.md` has the rules, `dev/design/make.py` makes one page with all colours, parts, drawings and screens
- Every concept is a block on the platform of its module, one third higher with every right day. The dashboard, the classes, the exams and the
  journey show it. `assets/scene.js` draws all of it from the answers of the student
- A page of a class: the picture on a stage, few words beside it. The trail at the top shows every step, the green button says what comes next
- Dark colours, in the settings on the dashboard. Light is the normal one
- A drawing grows until it fills the stage. The number of a thin part of a bar stands above it, so no other bar covers it on a phone
- The map of a module has no empty places any more: ideas without a connection stand beside each other
- A module that is not written yet says so, and not "0 of 0 mastered". A part of a drawing can start with a bold word
- The font is Recursive, free and inside the skill. Before: Nunito
- A course that exists gets all this at its next start. Its texts and the progress stay as they are

## 1.1.1

- An empty folder opens the form, too. Before, the guide asked for the text version there. The form asks where the material is
- `dev/form_test.py --empty` tests this

## 1.1.0

- The first questions come as a form with options (`AskUserQuestion`), not between other text. The text version is only for apps without such a tool
- New questions: one career with better examples, hobbies, the city and country where the student lives, and the place of their dreams. Interests are gone
- Fewer and better examples from the student's world: about 1 page in 3 and 1 question in 3. Of 10 questions with a scene, 5 career, 3 hobbies, 2 places.
  `check` counts them. New rules say when a scene is only decoration
- Courses with `interests` still work and stay as they are. `references/changes.md` says how they get the new way

## 1.0.0

- The first complete version: from the first sentence to the dashboard, in English, Spanish and Brazilian Portuguese
- `SKILL.md`: what to do for everything that a student asks. The note "not finished yet" is gone
- Nothing invented, stricter: in the second look every hard question needs the words of the files that prove it. An idea that the files connect
  with nothing else can have fewer hard questions. `check course` lists words of the pages that are in no file
- `evals/`: test requests in the format of the skill tool. `dev/package.py` makes the file that can be shared


## 0.9.0 (not finished)

- `marks`: what the student marked, with source and answers. `--solve` closes it, `--void` takes away the answers to a wrong question
- A changed file: new page numbers are corrected in the whole course, and `changes` shows every line that uses a changed page
- Other interests: older answers stay in `before`, so old texts can stay
- An older course gets the new format by itself, after a copy. A new version of the skill makes the pages again, and the start file finds the skill
- `references/changes.md`. Nothing of this touches the answers of the student


## 0.8.0 (not finished)

- The dashboard is complete: study time of every week, the last exams, and with an exam guide how ready the student is (an estimate)
- `show progress`: "What have I mastered?" answered in the chat, in 3 languages, with the same numbers as the dashboard
- `references/progress.md`: what to say about the numbers, and what nobody can know
- Not there yet: changes in a course


## 0.7.0 (not finished)

- Exams: after every module, at the end, a mock exam with the size and weights of the real one, and a retake from the next day on.
  The course makes them itself, always with new questions first. `exam M01` says which new questions Claude must write
- Parts of 15 questions at most. The student can go back, change an answer, and mark a question for later. The window was closed?
  It goes on at the same question. No feedback before a part is handed in, and then for every question
- The result: right answers, what changed for every idea, the pages to read again, the map
- `5-questions/guide.txt`: the exam guide, only from the files of the student
- The phone: the menu fits with three pages
- Not there yet: the whole dashboard, changes in a course


## 0.6.0 (not finished)

- `build` makes the pages of all complete modules, `serve` and `Start studying` open them. A student can study with it from here
- A class: one idea on every page, a diagram, an easy exercise, the original page of the file, notes, a small party after every chapter
- The daily review: rounds of 15 questions at most, what is wrong comes back at the end. Closed in the middle? It goes on where it was.
  An error that belongs to another idea does not count for this one: it gets one more question
- Two ideas confused two times: the page puts them side by side
- The study server judges every answer. No solution is in the pages, not even hidden
- Time counts only while the student is active. Every answer is saved before the page goes on, with a copy of the last 7 days
- "Not clear" keeps a note for Claude. The skill marks doubtful questions itself: known idea, same question wrong two times
- Settings: celebrations off, questions a day
- Not there yet: exams, the whole dashboard, changes in a course


## 0.5.0 (not finished)

- The questions: 3 to 9 for every KT, in three levels and six types, with feedback and scenes from the world of the student.
  A wrong option says which KT was confused. Some questions are kept for the exams
- `check questions` looks at all of them together: how many, which levels, options that show the solution by their length, the same
  question twice, too many scenes of one interest, KTs of a later module
- Nothing invented: names and numbers that are in no file of the student are a problem. A calculated number needs its `calc:`,
  and the script calculates again. Other words that are not in the files come as a list for Claude
- `compare.txt`: a page for every two ideas that people confuse
- `blind M01`: the questions without solutions, for a second look. `--answers` shows every difference
- The 3 sample courses have all their questions: 675. A fresh Claude session answered them from the files: 673 were the same
- New rules for Claude: `references/questions.md`
- Not there yet: the pages in the browser, exams, daily review

## 0.4.0 (not finished)

- The knowledge map: one line in `kt.txt` for every idea that can be tested alone, with what it needs, what people confuse with it,
  and what is used together with it. `check` finds circles, links that say nothing new, names that are almost the same, a wrong
  order, and ids that disappeared although the student has answers for them
- Every idea has exactly one home page. Nothing is used before it is explained, and every page of the student is used somewhere
- `check` makes three files again when something changed: `graph.md` (the map as a picture, in the language of the course),
  `coverage.md` (what every class has, and what is missing) and `map.json` (all links in both directions)
- All 10 diagrams are drawn now: also cycle, steps, table, tree, side by side, and lines that grow. Words on the arrows, a closed way,
  units like % and R$, programs, and formulas that look like in a book. Everything without internet and without a package
- New rules for Claude: `references/knowledge.md`, and `classes.md` with all diagrams
- The 3 sample courses have all their classes: 21 classes with 71 pages
- The tests run in smaller parts, side by side
- Not there yet: questions, the pages in the browser, exams, daily review

## 0.3.0 (not finished)

- The syllabus: `outline` shows every page in one line, how many classes fit before the exam, and for how many classes there is
  material. `show syllabus` makes the message for the student in 3 languages: goals, modules, classes, minutes, the files behind
  every module, what is left out, and the time
- The time comes from simulated students who study the course with the real engine, reviews included: when all classes are read,
  when most of it is mastered, and if there is enough time before the exam. Not enough? It says what fits
- No false promise for an exam in less than about 4 weeks: the message says how much is probably mastered on that day
- The skill stops there until the student says yes. `check` complains about everything that was written before
- The journey: `show journey`, with names, goal and one line for every class from the world of the student
- `check course` looks deeper: goals that nobody can test, sizes, pages of the student without a place, texts in the wrong language,
  journey and class pages
- New rules for Claude: `references/syllabus.md`, `your-world.md`, and `classes.md` for step 6
- A page range with a typing error (`S01-p1 to S01-p9999999`) is a problem with its line now. Before, it could take minutes
- Not there yet: KTs, questions, pages of a real course, exams, daily review

## 0.2.0 (not finished)

- `extract`: reads .txt .md .csv .pdf .docx .doc .xlsx .xls .pptx .ppt .jpg .jpeg .png
  - PDF letter by letter: titles, lists, tables, columns, code, 10^3 and H_2O. Words that were cut at the end of a line are whole again,
    and the accents of science papers (LaTeX) are at their letter
  - Excel: values, and what the formulas do, with the names of the cells. Charts in Excel, Word and PowerPoint: their numbers
  - PowerPoint and old Office files: with Microsoft Office or LibreOffice, hidden, with a time limit and without macros. Hidden slides and speaker notes, too
  - The pages that Claude must see come in a few images, 4 slides or 2 book pages in one
  - Finds the language, repeated lines, the same page twice, slides that are built up step by step, and files with a password
  - A second run reads only new and changed pages. Notes and corrections stay
- `2-raw-content/report.md` explains every page, and `check` compares it with the raw files
- The first conversation in English, Spanish and Brazilian Portuguese: `references/first-conversation.md`
- `new` does not take an exam date that is over, and says the next one
- How to look at pictures and explain them: `references/extract.md`
- The sample courses have real files now: 3 PDF, Word, PowerPoint, Excel and text files, 3 photos, and old Office files
- Tests: every file type, damage inside every file, all ways of a picture, the real Office programs when nobody uses them
- Not there yet: course texts, questions, pages of a real course, exams, daily review

## 0.1.0 (not finished)

- The command `mastery.py` with `setup`, `new`, `status` and `check`
- Readers for every text format of a course. A mistake shows the file and the line, also inside a diagram
- The mastery engine: right on 3 different days, memory, time, questions with more than one KT, exams
- The look of the 4 main screens in 3 languages: journey, class page, exam result, dashboard. For computer and phone
- Drawings from one line of text: boxes, time line, bars, picture with names, and the map of the KTs
- 118 icons, one font and the fixed texts of the pages. Everything works without internet
- Tests: the example of the plan day by day, 8 types of simulated students, random damage in every file, drawings
- 3 small sample courses: English, Spanish, Brazilian Portuguese
- Not there yet: reading the files, course texts, questions, pages of a real course, exams, daily review
