# The knowledge map: 4-knowledge/kt.txt

One KT is one idea that can be tested alone. The skill counts the mastery for every KT, so this file decides what the student
sees on the dashboard, what comes back in the reviews, and which page a wrong answer leads to. Write it before the pages.

```text
# id | name | type | needs | vs | with
# M01-C01
interest | Interest | concept | | |
interest-rate | Interest rate | fact | interest | |
# M01-C02
simple-interest | Simple interest | concept | interest-rate | |
compound-interest | Compound interest | concept | simple-interest | simple-interest | same-unit
```

One line for one KT, always 6 fields, empty is fine. A line `# M01-C02` says which class explains the KTs below it. The order of
the lines is the order in which the student learns.

| Field | Rule |
|---|---|
| `id` | small letters, numbers and `-`, no accents. **It never changes,** also when the name changes: the answers of the student hang on it |
| `name` | what the student reads, in the language of the course. 30 letters at most, because it stands in a small box |
| `type` | `fact` (a date, a name, a place), `concept` (what something is or why), `how-to` (a calculation, some steps), `choice` (when to take which) |
| `needs` | the KTs without which nobody understands this one. Only the nearest: not `interest` when `simple-interest` needs it already |
| `vs` | KTs that people confuse with this one. They give wrong options, and a page that compares both |
| `with` | KTs that are used together in one task. They give the hard questions |

## Find the KTs

1. Take one class of the syllabus and read its pages in `2-raw-content`.
2. Ask for every page: what can the student say or do after it that they could not before? Each answer is one KT.
3. Write its name, and one question that tests only this KT. No such question? It is too large or too small.

| Too large | Right | Too small |
|---|---|---|
| Interest | Compound interest | In year 2 the interest is 110 |
| The heart | The mitral valve | The word "bicuspid" |

- Too large: two people can both be "half right". Make two KTs. Too small: it is a detail of another KT. Put it on that page.
- **3 to 5 KTs for a class of 12 minutes,** 8 at most. Everything that the files repeat or mark as important is a KT. An example,
  a joke or a story is none.
- **Two halves of one fact are one KT.** "The Moon makes no light" and "the Moon reflects the light of the Sun": who knows one knows the other, and
  their questions would be the same. Every KT needs up to 9 questions that are really different. You cannot think of them? Join it.
- A list with 7 names is one KT when the student must know the list, and 7 KTs only when every name has its own explanation.
- The same idea on two source pages is one KT. The script finds names that are almost the same.
- Only ideas that are in the files. An idea is missing that the others need? Ask the student for material, or write it in
  `before:` of the syllabus.

## The relations

- `needs` decides the order: a base stands before what needs it, in this file and on the pages. 4 at most. No circle: `a` needs
  `b` needs `a` can never be learned.
- Many KTs of a class need nothing? Fine for a list of dates, strange for mathematics. Look again.
- `vs` is only for real confusions, that you know from teaching this subject: simple and compound interest, veins and arteries,
  two dates in the same year. Not every pair of things that are different. Write it in one of the two lines.
- `with` is optional. Look for tasks from real life that need both.

## In which order

- Up to 15 classes: all KTs at once. More: the KTs of one module, then its pages and its questions, then the next module.
  `status` says which one is next.
- `check knowledge` after every module. It says file, line and what to do. It also makes three files, so never write in them:
  `graph.md` (the map as a picture, for the student: VS Code and other programs show it), `coverage.md` (what every class has,
  and what is missing) and `map.json`.
- Look into `coverage.md` when a module is written: every class has its KTs, and every source page is used. A page of the files
  that no class needs goes to `# Not included` in the syllabus, with the reason. Tell the student.

## Later

The student has answered already? Then ids are fixed. A new idea gets a new line. An idea that is not needed any more moves below
a line `# retired` at the end, with its id: its answers stay in the history, and it is not asked again.
