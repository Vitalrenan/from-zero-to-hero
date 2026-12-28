# The syllabus: 3-course/index.md

The student sees the whole course on one screen and says yes before you write a class. Now a change costs a minute. Later
it costs hours, and the student has already studied the wrong things.

## The way

1. `outline`: every page in one line, how many classes fit before the exam, and for how many the files have material.
2. Read the raw files in `2-raw-content`. Up to about 100 pages: all of them. More: the pages that the goals need, and the
   part that the student has chosen.
3. Write `3-course/index.md`. Goals first, then modules and classes.
4. `check course`, and correct until it says "No problem found."
5. `show syllabus --language pt-BR`, with the language in which the student writes to you: en, es or pt-BR. The titles stay in
   the language of the course. It prints the finished message: your goals and titles, the files behind every module, and
   dates from simulated students. Send it word for word. Your own words go above it, three short lines at most: what you
   left out, or an open question about the files.
6. **Stop.** The question is the last line, because nobody reads what stands after a question. No journey, no class, nothing
   "already prepared".

## The file

```text
---
course: Money basics
language: en
for: Everybody who saves money or takes a loan
before: Nothing. Percentages are explained
---

# Goals
- Choose the cheapest of three loans
- Calculate how savings grow

# M01 Interest | S01-p1 to S01-p14, S04
- C01 | What is interest? | 10 min
- C02 | Simple and compound interest | 12 min
- C03 | Months and years | 14 min

# M02 Loans | S01-p15 to S01-p17, S02-sheet-Loans, S03, S04
- C01 | The cost of a loan | 12 min
- C02 | Comparing loans | 14 min

# Not included
- Taxes: not in your files
- Cover and thanks | S01-p18 to S01-p19
```

Write in the language of the course. Only the words for the script stay in English: `course:`, `for:`, `# Goals`,
`# Not included`, `to`, `min`.

| Part | Rule |
|---|---|
| Goals | 2 to 7. Each one starts with something that you can see a person do: choose, compare, explain, calculate, put in order. Nobody can test "understand interest" |
| Module | One large idea, 2 to 7 classes. It ends with an exam. After `\|` stand all pages that it uses, `S02` = the whole file |
| Class | 10 to 20 minutes, one clear question that it answers. Count the new ideas: 3 = 10 min, 4 = 12 or 14 min, 5 = 16 min |
| Title | What it is about, in the words of the files. 60 letters at most. Not "Introduction", not "Chapter 2" |
| Submodule | Only in a module with more than 7 classes: a line `## M01-A Title` before its classes. Then every class of the module is in one |
| Not included | `- what: why`, and with pages `- what: why \| S01-p20 to S01-p25` |

## How to decide

- **Goals first.** What for? An exam: what the exam asks. Work: what they do with it. Curiosity: what they could explain to
  a friend. A page that serves no goal is not included.
- **What must be known before comes first.** This counts more than the order of the files. Two modules that do not need each
  other: first the one that is closer to the goal or the career of the student (`profile.json`).
- **One idea, one class,** also when it stands in three files. Name all its pages.
- **Small material, small course.** One photo can be one module with one class. Much time until the exam is no reason for more
  classes: a class needs 3 new ideas that stand in the files. Do not stretch it, and do not fill it with what you know.
- **More material than time?** Propose a course that fits the date: what the goals need, what the teacher marked, what counts
  most in the exam. The rest goes to `# Not included` with "no time before the exam". More than 60 classes are several courses.
- **Every page needs a place,** in a module or in `# Not included`. A page can be in several modules. `check` names the ones
  that you forgot. Only empty and skipped pages need none. Exercises and old exams go to the module of their subject: they
  show what will be asked.
- **Something is missing in the files** that the goals or an exam guide need? Write it without pages: `- Taxes: not in your
  files`. Then the student can bring it.
- **An exam guide** decides the goals, and how much every subject counts: more points, more classes.
- **Two files disagree, or a page looks wrong or old?** Do not choose in silence. Write `ask: …` for the page in
  `2-raw-content/new.md`, run `extract`, and put the question above the syllabus.
- **Pictures that you have not seen yet** are no problem now. You look at them module by module, before you write its pages.

## The answer

| The student | You |
|---|---|
| says yes in their own words | write the day of today in `course.json`: `"approved": "2026-12-28"`. Go on with step 4 |
| says "yes, but without class 3" | that is a yes to exactly this. Change it, `check course`, say in one line what is different, write the day, go on |
| wants less, more or another order | change it, `check course`, show the new syllabus, and stop again |
| asks something, or answers something else | answer it, and end with the same question. This is no yes |
| has said before "do everything, do not ask me" | show it and stop all the same, this one time. Nobody can say yes to something they have not seen |

Never write `approved` without a yes to the syllabus that the student has seen. `check` complains about everything that
exists without it.
