# The questions: 5-questions/M01.txt

One file for every module, after its pages. Everything that the student can prove later depends on them: a wrong or unfair question
costs trust, and a silly wrong option proves nothing.

```text
# compound-interest

id: compound-interest-e1 | easy | understand | S01-p12
scene: neutral
? An account pays compound interest. When does it earn interest on its interest?
+ In every period, on the amount and the earlier interest
- simple-interest | Never, only on the starting amount
- self | Only in the last period
- self | In every period, but only on the earlier interest
! Compound: the interest is added, and the next interest is paid on everything.

id: compound-interest-m1 | medium | apply | S01-p12
scene: business owner
? You put 1,000 of your shop's profit in an account with 10% compound interest a year. How much is there after 3 years?
+ 1,331
- simple-interest | 1,300
- self | 1,100
- self | 331
! 1,000 → 1,100 → 1,210 → 1,331. Simple interest gives 1,300.
calc: 1000 * 1.10 ** 3 = 1331
```

- `id`: KT, letter of the level (`e`, `m`, `h`), number. **An id never changes and never comes back for another question.**
- After it: level, kind of thinking, source pages. `scene:` is always there: `neutral`, or an answer from `profile.json`, exactly as it stands there.
- A long question goes on in the next line, with 2 spaces before it.

## How many

`status` says the number for this course. The parts in brackets carry `exam: yes`: the student sees them for the first time in an exam.

| KTs in the course | easy | medium | hard |
|---|---|---|---|
| up to 40 | 2 | 4 (1) | 3 (1) |
| 41 to 70 | 2 | 3 (1) | 2 |
| 71 to 130 | 1 | 3 (1) | 1 |
| 131 to 250 | 1 | 2 | 1 |
| more | 1 | 1 | 1 |

## Three levels

Keep the level in the id and the level in the question header consistent. The practice engine reads both. Where the material and the question budget allow, make the two medium practice items test different applications, and vary the situation between hard questions. Name the specific concept behind each wrong option so that extra practice addresses the actual mistake. Keep reserved exam items separate.


| Level | Kind | The student must | Words |
|---|---|---|---|
| easy | `remember`, `understand` | recall, recognise, say it in other words | 25 |
| medium | `apply`, `analyze` | use the idea in a short case, calculate, find the cause | 50 |
| hard | `analyze`, `evaluate` | decide in a real situation, with 2 to 4 KTs together | 80 |

An option has 16 words at most, the feedback 40. Hard has a line `kts: compound-interest, same-unit`: the KT of the question first.
Every wrong option of a hard question fails in exactly **one** of these KTs, so one wrong answer shows what to repeat. Use only KTs of this module or of
earlier ones, and at least one hard question outside the exams needs only KTs up to its own class.

## Six types

| `type:` | Good for | Lines |
|---|---|---|
| (none) | everything | 1 `+`, 3 `-` |
| `two` | rules, conditions | 2 `+`, 3 `-` |
| `pairs` | words and meanings, causes and results | 3 to 5 `= left :: right`. Every right side fits only once |
| `order` | events, steps | `1 first`, `2 second`, `3 third` … |
| `number` | calculations | `= 1331`. `~ 0.05` allows a small difference. Name the unit in the question |
| `word` | a new word, a name | `= outorgada`, one line for every correct form. Large letters, accents and points do not count |
| `picture` | parts, places | `picture: S01-p5`, then like (none) |

At least 4 types in a module. Choosing is easier than remembering: use `number` and `word` where a short answer is certain.

## Wrong options

- `- simple-interest | 1,300`: the KT that the student confuses, or `self` when it is an error inside this idea. The skill
  counts it. After the same confusion two times the student gets the page that compares both. So the KT must be the real reason.
- Take them from `vs` in kt.txt, from typical mistakes, and from one missing step of the calculation. They sound right to somebody who does not know the idea.
- **Wrong in every reading.** Ask about each one: could a good student defend it with the files? Then change it.
- The same form and about the same length as the right one. The script complains when the longest one is right too often.
- No tricks, no jokes, no "not" hidden in the sentence, no "all of the above".

## The feedback

One or two short sentences: why it is right, and where the most likely wrong way goes. No "Correct!": the page says that.

## Nothing is invented

- Every fact is in the files, on the page that the question names. This is also true for the wrong options about the subject and the feedback.
- A case may have its own numbers. Then `calc:` shows the way, and the script calculates again. A number that only belongs to the scene:
  `scene: soccer | 120`.
- No names for people in the cases. "A customer", "a nurse", "a student".
- Hard does not mean outside the files. It means more than one idea at the same time.
- **The trap of hard questions: a link that the files do not make.** The notes say "97% of the water is salty" and "the Sun turns water into
  vapour". "The salt stays in the sea" is true, but it is in no line, so it is invented. Mix only ideas that the files or the case itself connect.
- The files connect an idea with nothing more? Then fewer hard questions, at least 1, and the reason stands behind the KT:
  `# fresh-water | few: the notes give only two numbers`. Never fill the number with your own knowledge.
- A comparison from the scene must fit without help: a drop that falls from a glass is not rain. No good one? `neutral`.

## Whose world

**About 1 question in 3 has a scene. The others are neutral:** a direct question, or a case from the subject itself ("An account pays …").

- Of 10 questions with a scene: 5 career, 3 hobbies, 2 places (`lives`, `dream`). The scene is the exact text from `profile.json`:
  `scene: Lima, Peru`.
- Write all questions neutral first. Then choose the ones where somebody in this scene really needs the idea. Medium and hard cases
  fit best. A definition ("What is …?") is nearly always better without one.
- **The test:** take the scene out. Is the question just as good and shorter? Then the scene was decoration: leave it out.
- `exam: yes`: a third at most, because a real exam is neutral.

Read "Is this scene good enough?" and "Rules for every scene" in `your-world.md`. Without a profile everything is `neutral`.

## Two ideas side by side: 4-knowledge/compare.txt

One block for every `vs` pair of kt.txt. The student sees it after confusing them two times.

```text
simple-interest vs compound-interest | S01-p11, S01-p12
same: Both pay interest for every period
differs: Paid on | the starting amount | the amount and the earlier interest
differs: 1,000 at 10%, 3 years | 1,300 | 1,331
remember: Compound: interest on interest
```

1 to 4 lines `differs:`, 90 letters at most in every part.

## The way

1. Write 3 or 4 KTs, then `check questions`. A mistake in your habit is cheap now. Then the rest of the module.
2. `check questions` also lists words that are in no file of the student. Look at each: a word of the scene is fine, a fact is not.
3. Write the blocks of `compare.txt`, then the full `check`.
4. **The second look.** `blind M01` prints the questions without solutions. Answer them from `2-raw-content` as if you had never seen
   them, write the lines in a file outside the course, then `blind M01 --answers <file>`. A hard question also needs its proof: the exact words
   of the files. The script looks for them, and you ask: does the answer follow from **these words alone**? A difference means: the question is
   unclear, two options are right, or the solution is wrong. Correct the question, not your answer. When the student allows helpers (agents), a
   fresh one with this sheet is better than you, because it did not write the questions.

Do not show the questions in the chat: the student would see the solutions.

## Visual explanations after answering

Where a relationship, calculation or common misconception is clearer with a drawing, add one `visual:` after the required feedback. Follow the diagram syntax in `classes.md`. Use a self-contained diagram (all kinds except `picture`). For a specific misconception, add `mistake:` with the **exact text** of the earlier wrong option followed by `|` and its diagram. One drawing per wrong option. Match the student's language. The drawing inherits the question's source pages. Verify every label and number against those pages.

For example, for the question about choosing two different flavours from three, when one of the wrong options is `6 duplas`, finish the question with these lines.

```text
! A ordem dos sabores não muda a dupla. Há três pares possíveis.
visual: illustration | Primeiro par :: berry Morango + cocoa Chocolate | Segundo par :: berry Morango + lemon Limão | Terceiro par :: cocoa Chocolate + lemon Limão
mistake: 6 duplas | illustration | Comece pelo morango :: berry Morango + cocoa Chocolate | Inverter a ordem dá a mesma dupla :: cocoa Chocolate + berry Morango
```

Give the reason in the text even when there is a drawing. Do not put any part of the solution in the prompt. After the last attempt, the correction shows the matching drawing or the general one. If several wrong options match, the first in the file wins. Exams show these drawings only in the results.
