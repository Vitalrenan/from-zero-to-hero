# The pages of a class

One file for every class, after the KTs of its module are in kt.txt. One page = one screen: one idea, one picture. Everything long
goes behind the button "Notes".

`3-course/M01-interest/C02-simple-and-compound-interest.md`

```text
---
class: Simple and compound interest
goal: Compare two offers with different kinds of interest
minutes: 12
---

# Interest on interest

## Compound interest
kt: compound-interest
uses: simple-interest
from: S01-p12, S02-sheet-Savings
idea: You leave money in the bank for some years, and every year it earns interest. With compound interest, next year's interest is calculated on the earlier interest, too.
- You start with 1,000, at 10% a year. In year 1 you earn **100**
- In year 2 the bank calculates 10% of 1,100, so you earn **110**
- In year 3 it is 10% of 1,210: you earn **121**, because the amount has grown again
diagram: bars | start 1,000 | year 1 1,000 + 100 | year 2 1,100 + 110 | year 3 1,210 + 121
exercise: compound-interest-e1
more: Total = start × (1 + rate) to the power of the number of periods.
world: business owner | Your shop saves 1,000 for a new oven, at 10% a year. After 3 years it has 1,331.

done: You can now explain why 10% for 3 years is more than 30%.

overview: boxes | Start > Interest > New start
```

`# …` is a chapter, `## …` is a page. Title and minutes are the same as in the syllabus.

| Line | Rule |
|---|---|
| `kt` | the ideas from kt.txt that are explained here for the first time, 1 to 3. This page is their home |
| `uses` | ideas from earlier pages that come back. Optional |
| `from` | the source pages. They must be in this module of the syllabus |
| `idea` | 2 or 3 short sentences: what this is, and which problem it solves. Read first, so it gives the context for everything below |
| `- …` | 3 to 5 bullets. Each one is a whole sentence that is clear alone. The important word or number in `**bold**` |
| `diagram`, `picture`, `formula`, `code` | one of them on every page, see below |
| `exercise` | an easy question about what was just read, after every 2 or 3 pages: `compound-interest-e1`. You write it later, with the questions of this module |
| `more` | "Notes": the reason, a second example, the exact definition. 80 words at most. Optional |
| `world` | one example from the world of the student: the name of the answer, `\|`, 20 words at most. **On about 1 page in 3, never on two side by side**, and only when it passes "Is this scene good enough?" in `your-world.md` |
| `differs` | only when `world` is a comparison: where it stops being true. 20 words at most |
| `done` | end of every chapter: what the student can do now. Exact, no praise |
| `overview` | end of the class: one diagram with everything |

**Limits:** 85 words for idea and bullets together, 60 letters for a title, 6 pages in a chapter, 4 chapters and 12 pages in a
class. `check course` counts them. Too long? Two pages, or the rest into `more`. Never a smaller letter.

## How to write a page

- **First the context, then the details.** Somebody who never heard of this opens the page: after the idea they know what it is, what it is for, and why
  it stands here. Only then come the cases, limits and numbers.
- **Short is good, cut off is not.** A bullet keeps its subject and its reason. Weak: "Fixed: stays the same". What stays the same? Good: "With a
  **fixed** rate, the interest stays the same for the whole loan". Weak: "Costs more". Good: "A longer loan has smaller payments, but **costs more** in total".
- Labels in a drawing follow the same rule: what two sides are for, not only their names.
- What the class exercise asks stands on the page, not only in the notes.
- Read the page again without the files. Is there a word that nobody explained, or a "what does this belong to?" Then it is not ready.
- Explain directly, inside the subject. The student came for the subject: bullets, notes and diagrams never talk about their job or hobbies.
- Short, daily words. One new word for one new idea, explained where it appears first, and always the same word after that.
- First the example with numbers or a case, then the rule, if the idea is new for most people.
- Everything stands in the files. A missing step in the files is an `ask:` for the student, not a chance to add facts.
- `more:` is the place where facts slip in from your own knowledge ("measured against the distant stars"). True is not enough: which line of the
  files says it? None: leave it out. `check course` lists the words of the pages that are in no file. Look at each one.
- The order inside a class: what the next page needs comes first. Two things that people confuse stand side by side.
- What the subject asks for: mathematics a solved example, history causes and results, law a rule and its exception,
  languages the word in a sentence, programming a few lines with the important one marked.

## Illustrations and decisions

Before writing a page, identify the relationship the student needs to see and its exact source in `from:`. Choose the clearest representation. Use `boxes` for a process, `pair` for a contrast, `branch` for choices and `illustration` for an example built from objects. Prefer the student's original image and numbered labels for precise spatial details. If the source lacks a fact, flag the gap instead of illustrating a guess.

Create the drawing while you write the lesson. Use the student's language for all visible text. The fixed symbol names below work in every language. The course draws them locally. No image service is needed.

```text
diagram: branch | Is the key valid? | Yes :: Open the document | No :: Ask for a new key
diagram: illustration | The user sends a request :: user Reader + arrow Sends + server Server | The server returns a document :: server Server + arrow Returns + file Document
```

- `branch` takes a question (90 characters maximum) and 2 to 4 paths of `condition :: outcome` (32 and 80 characters).
- `illustration` takes 1 to 4 frames separated by `|`. Each has a caption (90 characters maximum), then `::`, then 1 to 4 items separated by `+`. Each item is a symbol name, one space and a visible label of up to 28 characters. Available symbols are `berry cocoa lemon user server data cloud key file cell coin box arrow`.
- Describe the relationship in each caption. A reader who cannot see the shapes must be able to follow the explanation. Use one frame per step. The reader can step back, show all frames or enlarge the drawing.
- Check the source, labels and reading order. Shorten a long caption or split a complex drawing. Never paste SVG, markup or a remote URL into a diagram.

## Something to look at

Every page has exactly one. It shows the idea of this page, not only its title. If you can cover the text and still understand the
point, it is good.

| The page is about | Line | Limits |
|---|---|---|
| things that lead to each other, somebody gives something to somebody | `boxes \| Bank > (lends) * Shop > (pays back) Bank` | a word on an arrow in `( )` |
| a way that is closed | `boxes \| Vein > Heart x> (the valve closes) Vein` | after `x>` always the reason |
| something that starts again and again | `cycle \| Sea > Clouds > Rain` | 3 to 6 stations, no words on the arrows |
| what somebody does, one after the other | `steps \| Find the pulse \| Count for 30 seconds \| * Multiply by 2` | 2 to 7 |
| events, dates | `timeline \| 1820 :: Porto \| * 9 jan 1822 :: Dia do Fico` | |
| two or three things that people confuse | `pair \| Simple :: on the start :: 1,300 \| * Compound :: on the new amount :: 1,331` | 2 or 3 sides, the same lines on every side |
| many things with the same questions | `table \| Valve :: Side \| Tricuspid :: right \| Mitral :: left` | first the head, 2 to 5 columns, 2 to 8 rows |
| parts, kinds, what belongs to what | `tree \| Loan > Interest, Fees \| Fees > Contract` | 4 levels, 6 names below one name |
| amounts | `bars \| year 1 1,000 + 100 \| * year 2 1,100 + 110` | one unit for all: `15%`, `€ 20`, `20 kg`. After `+`: the growth |
| something that grows or falls | `lines \| year :: 0 :: 10 :: 20 \| Simple :: 1,000 :: 2,000 :: 3,000 \| * Compound :: …` | first the line below, then 1 to 3 lines with 2 to 12 numbers |
| a picture of the student: a map, a cell, a chart | `picture: S01-p12`, without `diagram:` | often better than a drawing |
| the parts in such a picture | `diagram: picture \| 1 Left atrium \| 2 Left ventricle`, and `picture: S01-p5` below | the numbers must be in the picture |
| a formula | `formula: total = start * (1 + rate)^n` | see below |
| a program | `code:` and the lines below, each with 2 spaces before it | `* ` marks the important line |

- The drawing stands on a large stage and grows until it fills it. Three boxes with short words get large and are easy to read, eight stay small.
- `*` marks the one important thing. Never more than one in a drawing, sometimes none.
- Several lines of boxes: every `|` starts a new line.
- Only facts from the files, also here. A number that you calculated yourself is fine when the page shows how.
- Numbers look like in the language: 1,331.50 in English, 1.331,50 in Portuguese, in Spanish like in the files.

**Formulas** are drawn like in a book. `*` is ×, `/` is a fraction: `(a + b) / (c + d)`. Also: `x^2`, `x_1`, `sqrt(x)`, `root(3)(x)`,
`sum_(i=1)^n`, `abs(x)`, `vec(v)`, `alpha`, `Delta t`, `<=`, `!=`, `+-`, and for chemistry `6 CO_2 + 6 H_2O -> C_6H_12O_6 + 6 O_2` and
`Ca^2+`. Two formulas: `|` between them. A formula alone explains nothing: show it with numbers in the bullets.

## The order of the pages

- `kt:` names an idea on one page only. It comes back later? `uses:`.
- What an idea needs (`needs` in kt.txt) is explained before it, on an earlier page or in an earlier class.
- A page can go deeper into an idea that is known already, like a second example or the steps to do it. It has only `uses:`.
- Every source page of the module stands in some `from:` at the end. `coverage.md` says which one is missing.
