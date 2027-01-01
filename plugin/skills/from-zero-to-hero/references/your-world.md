# The world of the student

Career, hobbies and places from `profile.json` give the scenes. **Most of the course has none:** the explanations are direct, and the cases
come from the subject itself. A good scene now and then shows the student that the course is theirs. One on every page
feels forced, and a weak one makes the idea harder. The facts always come from the files: a scene never changes an idea, a number or a right answer.

## How much

| Where | How many | Whose world |
|---|---|---|
| Pages, `world:` | about 1 in 3, never two side by side. Fewer when nothing fits | the answer that fits best |
| Questions, `scene:` | about 1 in 3, on every level | of 10 with a scene: 5 career, 3 hobbies, 2 places |
| Exam questions | 1 in 3 at most. The final and the mock exam have none | the same |
| Lines of the journey | about 1 in 3 | the theme, career |
| Goal of the journey | the one task | career |

- `lives` and `dream` are both places. An answer is missing? The others take its part.
- **First write everything neutral. Then choose** the pages and questions where a scene helps most. Do not go through the list and look for
  a scene for each one: this is how the forced ones are made.
- `check course` and `check questions` count, and `check questions` shows the shares.

## Is this scene good enough?

It needs a yes to both questions. If not: `neutral`, or no `world:`.

1. **Would this really happen there, and does somebody there need exactly this idea?**
2. **Is it easier to understand with the scene than without it?**

| Weak: only decoration | Good: the idea is really used |
|---|---|
| "On the podium of costs, which loan comes first?" (Formula 1) | "A restaurant borrows 10,000 for a new oven. Which offer costs less?" (chef) |
| "A player comes in for the second half. Which interest comes in every year?" (football) | "A club pays for its pitch lights in 24 months. How much more than the price is that?" (football) |
| "In Tokyo there are many trains. What is a rate?" (place) | "You save for a trip to Tokyo at 5% a year. How much is there after 2 years?" (place) |

A word from the hobby with the same sound or look as the idea is always the weak kind: podium, pit stop, second half, final whistle.

## The journey: 3-course/journey.md

The first thing that the student sees: the whole way, from module 1, class 1 to the end. Write it after the yes to the
syllabus, for the complete course.

```text
theme: cooking
goal: As a business owner, choose the best loan for a new restaurant
icons: tools-kitchen-2, building-store, plane, building-castle
M01 | Why borrowed money costs more than you got
M01-C01 | The price of money, and how to read it in an offer
M01-C02 | Interest on interest: why 3 years at 10% are more than 30%
M02 | Your restaurant needs an oven: which bank costs less?
```

| Line | Rule |
|---|---|
| `theme` | The `theme` of `profile.json`. Its icon is the sign of the course |
| `goal` | The last stop: a task from the career that uses the goals of the syllabus. 120 letters at most |
| `icons` | 1 to 8 names from the list below, the theme first, then the other answers. Leave the line out if nothing fits |
| `M01`, `M01-C01` | One line for every module and every class, 80 letters at most: why this idea matters. About 1 in 3 seen from their world |

- **The idea must be in the line.** "Interest on interest: why 3 years at 10% are more than 30%" says it. "The secret ingredient!" is nothing.
- Modules, classes and exams are always called that. Never rename them after the hobby ("Recipe 3"): the student did not see that it was
  meant for them, and did not know what it was. The lines do not have to talk about the theme either.
- The script adds titles, numbers and minutes. Do not write them.
- The language is the language of the course, like in the syllabus.
- **No answers in the profile?** `theme: neutral`. The goal is a task from normal life or from the exam, and the
  lines say in plain words why the class matters.

Then `check course`, and `show journey --language pt-BR`, with the language in which the student writes to you. Send it word
for word. Below it: what you do next, and when the first module will be ready to study.

**Icons:** `ball-football` (soccer), `ball-american-football`, `ball-baseball`, `ball-basketball`, `ball-tennis`,
`ball-volleyball`, `barbell`, `beach`, `bike`, `book`, `book-2`, `brain`, `briefcase`, `brush`, `building-bank`,
`building-bridge`, `building-castle`, `building-monument`, `building-store`, `bulb`, `calendar-event`, `camera`, `car`, `cat`,
`chalkboard`, `chart-line`, `chef-hat`, `chess`, `clock`, `code`, `coffee`, `coins`, `confetti`, `cpu`, `device-desktop`,
`device-gamepad-2`, `device-mobile`, `device-tv`, `device-tv-old`, `dice-5`, `dog`, `fish`, `flag`, `flame`, `flask`, `gavel`,
`grill`, `guitar-pick`, `hammer`, `hanger`, `heart-handshake`, `heart-rate-monitor`, `hourglass`, `leaf`, `luggage`,
`map-pin`, `masks-theater`, `math`, `microphone-2`, `microscope`, `motorbike`, `movie`, `music`, `needle-thread`, `news`,
`notes`, `nurse`, `palette`, `paw`, `pencil`, `perfume`, `plane`, `planet`, `plant-2`, `puzzle`, `rocket`, `route`, `run`,
`scale`, `school`, `scissors`, `shield`, `shoe`, `skateboarding`, `star`, `steering-wheel`, `stethoscope`, `swimming`,
`tools`, `tools-kitchen-2`, `topology-star-3`, `tractor`, `trekking`, `trophy`, `world`, `yoga`

## Rules for every scene

1. **The scene must carry the idea.** Interesting details without a purpose make learning worse.
2. **No new facts.** "A torn aorta is the most exciting scene" says something about the heart that is not in the files, and the
   student cannot check it. "The aorta: the main road out of the hospital" only says it in another way.
3. **First choice: a real use** in their world, like a restaurant that needs a loan. **Second choice: a comparison,** always
   with the point where it stops being true. In a question, only a real use.
4. **No good scene? Neutral.** Nothing is forced.
5. **Real people, teams, shows and brands:** only general facts that everybody knows. No invented results or quotes, no
   private life, no spoilers. Not sure? "A football club", without a name. The same for places: no price, law, number or custom that is not in the files.
6. **No clichés** about a job, a country or a gender, and no guess about the student. "Nursing" says it without a gender.
7. `deep` allows details that a fan knows. `light` stays with words that everybody knows.
8. Two hobbies or two places? Use both.
