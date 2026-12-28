# Exams

The course makes its exams itself. The student opens the page "Exams" and starts one: no chat is needed.

| Exam | Possible | Questions |
|---|---|---|
| Module exam, `M01` | after all classes of the module | 1 for every KT, 1 mixed one for 4 KTs, 2 easy ones of older modules |
| Final exam, `final` | after all classes | 60 at most, first what is not mastered |
| Mock exam, `mock` | after all classes, with an exam guide | as many as the real exam, with its weights |
| Retake | from the next day on | what was wrong, with new questions |

Parts have 15 questions at most. The answers count for the mastery when the part is handed in. After that the student sees every answer,
the reason, and what changed.

## The student asks for an exam

1. `exam M01` (or `final`, `mock`). It says one of these:
   - **Made:** give the link to the course: `serve`, then the page "Exams".
   - **It is there already:** the student is in the middle of it. Same link.
   - **KTs without a new question:** write them, see below. Then run it again.
   - **Classes that were not read:** say which ones, and ask. "Now" is fine: `exam M01 --anyway`.
   - **From tomorrow on:** a retake on the same day only tests the short memory. Say this in one sentence, and offer the pages.
2. A second exam after everything was right is not needed. The daily review keeps it in the memory.

**Do not write questions of an exam in the chat, and do not say what will come.** Then the exam proves nothing.

## New questions

`exam` names them with a free id: `loan-m5 | medium | exam: yes`. Write each one into the file of its module, with the rules of
`questions.md`:

- New means another case and other numbers, not the same sentence with one word changed.
- `scene: neutral` when the line says it: final and mock exam are like a real one.
- `and delete loan-m2`: a KT keeps its number of questions. Delete this block. The old answers still count.
- Never use the id of a deleted question again: its answers would belong to the new one.
- Then `check questions` and `exam` again.

## The exam guide: 5-questions/guide.txt

Only when the files of the student say how the real exam looks: number of questions, subjects, weights. Then write:

```text
# Exam guide | S05-p2, S05-p3
questions: 65
minutes: 130
pass: 70%
30% | Interest and time | M01, inflation
45% | Loans | M02
25% | Saving | M03-C01, savings-goal
```

- The first line names the pages where this stands. **No page, no guide:** do not fill it from memory, also when you know this exam.
  Offer it to the student: "Do you have the official guide? Then I can make a mock exam."
- After every weight: the name as the guide says it, then the modules, classes or KTs that belong to it. Together about 100%.
- `minutes:` and `pass:` are optional. Is a subject of the guide missing in the course? Tell the student. This is important before the exam.
- `check exams` tests the file.

## Talking about a result

- First what works, then at most 2 things to repeat, each with its page: "slides.pdf, page 12".
- "Wrong in the exam" is one answer. Two wrong days and a weak base say more: `status`.
- The student says that a question is wrong? Look at the source page before you answer. They can be right.
