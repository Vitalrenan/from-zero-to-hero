# The design system: a living notebook

Paper, ink, a marker, and blocks that grow. Every page of a course is made with the parts below, and nothing else.

- See it: `python dev/design/make.py <file.html>` makes one page with all colours, parts, scenes, drawings and screens. It uses the real
  style and the real code, so it is never old. In Portuguese, because the owner of the skill reads it
- Change it: `assets/style.css` (10 numbered parts), `assets/scene.js` (blocks), `assets/start.js` (`fit`, `grow`), `scripts/parts/draw.py` (drawings, map)
- Check it: `node dev/site/check.mjs`, and `node dev/site/check.mjs screens dark`. `tests/test_design.py` looks after the values: no colour in a rule, a
  dark one for every light one, nothing left over

It learned from [Designed to Scale](https://designed-to-scale.vercel.app/): a large scene with few words beside it, warm paper, a hard shadow
on buttons, a trail with numbers, one colour for every module, a button that names the next step. Nothing is copied. New here: the blocks that
grow with every right day, the circles, the world of the student, the road, letters from 18 px, and pages that work on a phone.

## The nine rules

1. **Paper and ink do the work. A colour always means something.** No colour only because it is pretty.
2. **A hard shadow means: you can press this.** Buttons and options have an ink outline and a hard shadow, and they sink. A card is never pressed,
   so it has only a pale line and a soft shadow.
3. **Green is the way forward:** the next step, right, mastered. One green button on a page. Two ways? The second one is white.
4. **The yellow marker shows the one thing that matters:** one word in a sentence, one box in a drawing, the class of today.
5. **One scene for every idea.** The stage has the picture, the rail beside it a few words. A small window: title, picture, words.
6. **You always know where you are.** The trail shows every step: number = page, pencil = exercise, flag = end of a chapter, trophy = the end.
   The button says what comes next.
7. **A note has one job, and its tone says which one:** see "Tones".
8. **What you learn grows.** One concept is a circle that fills up. On the stage it is a block: one third higher with every right day.
   A dashed line always means "not there yet": not started, not written, or how high it can grow.
9. **Every module has its colour, on every page:** folder, platform, bullets, boxes of its drawings.

## Values

All of them stand at the top of `assets/style.css`, first light, then dark. Light is the normal one, the student can change it in the settings.
Never write a colour into a rule: take a value, or a mix of two (`color-mix`). So the dark theme works by itself.

| Group | Values | For |
|---|---|---|
| Paper | `--paper` `--sheet` `--stage` `--grid` `--line` | the page, a card, the stage, its grid, pale lines |
| Ink | `--ink` `--soft` `--faint` | text, small text, dashed lines and what is not there yet. `--faint` is never used for text |
| Press | `--edge` `--drop` `--go` `--go-2` `--go-3` | outline, hard shadow, green, green under the mouse, a hint of green |
| Marker | `--mark` | the one thing that matters |
| Sign | `--sign` | what stands on a bright colour, also in the dark theme |
| Tones | `--amber` `--violet` `--blue` `--orange` `--red` `--green`, each with `-line` and `-ink` | notes and tags |
| States | `--new` `--learning` `--almost` `--mastered` `--refresh`, each with `-soft`, most with `-side` | the circle, the map box, the side of a block |
| Modules | `--m1` to `--m8`, on a page `--mod` | sand, teal, violet, rose, slate, olive, rust, indigo. After 8 they start again |

### Tones

| Tone | Class | Its job |
|---|---|---|
| Amber | `t-amber` | the world of the student |
| Violet | `t-violet` | the key idea, and everything about exams |
| Blue | `t-blue` | information, and what needs a refresh |
| Orange | `t-orange` | days in a row |
| Red | `t-red` | not yet |
| Green | `t-green` | right, done |

A module colour is never one of the five states, and a colour is never the only sign: a state also has a shape, right and wrong have an icon.

## Letters

One font, Recursive, in two voices. `dev/make_fonts.py` makes both files, together 84 KB.

- **label** (`--label`): letters of one width, drawn with a pen. Titles, buttons, tags, numbers, the small line over a title.
- **read** (`--read`): straight letters. Everything longer than a line.

Sizes: 30 title · 22 part · 18.5 small title · **18 text** · 15.5 small · 14 is the smallest anywhere. Lines of text: about 45 letters in the rail.

## Parts

| Part | Class | Note |
|---|---|---|
| Button | `.btn`, `.light`, `.slim` | green, white, small. A hard shadow, 48 px high (42 the small one) |
| Square with an icon | `.tile` | in front of a note or a course name |
| Folder | `.folder` | a module |
| Tag | `.tag` | a short fact: 14 min, 6 days in a row |
| Card, note | `.card`, `.note` | a card collects, a note says one thing |
| Circle, legend | `dot()`, `dots()`, `legend()` | one concept |
| Switch | `.switch` | two or three views. The chosen one is green, without a shadow |
| Badge, verdict | `.badge`, `verdict()` | right, not yet |
| Desk | `desk(head, stage, body)` | stage and rail. `low`: as high as its content. `one`: one column, for questions |
| Trail | `guide(out, trail)` | the line at the top of a class, a review, an exam, a training |
| Minutes | `dial(all, on)` | a circle with 12 minutes. Full: time of this block. Dashed: not there |
| How long? | `Focus.card(d)`, `.picks` | three buttons. The chosen one is yellow, and the green button below it says what starts |
| Clock of a block | `Focus.mark(root)`, `.focus` | in the line at the top: the time that is left, hide it, pause |
| Forgetting curve | `Curve.html(k, c)`, `Curve.show(box, k, c)` | one concept over the days. A line of ink on the colour of its module. Dotted: the future without a review. A mark for every answer, the blue sign for the next review. The numbers of a day stand under the mouse |
| Barbell | `barbell(kts, done)` | the training of today: a plate on each side for every concept. Dashed: it waits |
| Who trains | `.train` | large buttons with a circle, the reason and the number. The chosen one is yellow, and the green button below it says what starts |
| Quiet line | `beside(text, name, run)` | one question at the edge of the page. It covers nothing, and no answer is fine, too |
| Help and way on | `foot(help, back, next)` | the last thing in the rail. On a phone it stays at the bottom of the window |

## Scenes

`scene.js` draws the ground, slabs, blocks, cubes and flags from the data of the course. No picture files.

| Scene | Where |
|---|---|
| `Scene.course(d)` | dashboard, before an exam, result: every module a platform, every class a strip, every concept a block |
| `Scene.group(kts)` | start and end of a class, end of the review, the road |
| `Scene.one(id)` | the window of one concept, with the height that is still free |
| `Scene.town(icons)` | the journey: the world of the student, the theme in the middle |
| `Scene.thing(icon)` | one thing alone, like the paper of an exam |
| `dial()` in `.watch` | the page after a focus block, and its break: a large clock face instead of a scene |

A block: 17% high while the student is learning without a right day, then 1/3, 2/3, and full height when it is mastered or needs a refresh.

## Drawings

`draw.py` turns one line of a class into HTML, and `style.css` part 6 gives it ink. `fit()` turns a row that is too long into a column, `grow()` makes
a small drawing up to 1.3 times larger, until it fills the stage. No word moves to another line for it. So: few boxes, short words, and the picture gets large.

A drawing in steps (`illustration`) shows one step on a small window, and the green button goes through all of them before the next page. A large window
shows all steps beside each other.

## Movement

Something moves only when it says something: a button sinks, blocks rise, the place on the road breathes, paper flies after a chapter.
All of it stops with "less movement" of the computer, and the paper also with the setting. In a focus block no paper flies: it waits for the page after it.

## Before you add something

1. Is there a part for it already? Most new screens need no new CSS.
2. Which rule does it follow? No rule, no colour and no shadow.
3. Look at it in 360, 700, 960 and 1280 px, in light and in dark, with very long names. `check.mjs` does this for every page of a course.
