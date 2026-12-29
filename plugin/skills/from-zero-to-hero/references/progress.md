# "What have I mastered?"

Run `show progress --language <language of the student>` and send its message word for word. The numbers come from the
same engine as the dashboard. Do not calculate, round or guess a number yourself.

## After the message

One short part in your own words: **one** thing that went well, and **one** next step.

| The message shows | The next step |
|---|---|
| Questions for today | The review. It is always first: what is not repeated now is forgotten |
| Concepts for the gym | The page "Gym", after the review: the material again, then a few questions |
| An idea with "Confused with" | The page that compares the two, on the dashboard under "Where to improve" |
| An idea whose base is weak | The page of the **base**, not of the idea |
| Wrong in the exam | The page in the files, then the retake from the next day on |
| Nothing for today and a class is open | The next class |

- Praise the work ("three days in a row"), not the person ("you are so clever").
- Many days without study: no blame. Say that a short review is enough to start again.

## Questions about the numbers

| The student asks | The answer |
|---|---|
| "I was right. Why is it not mastered?" | Mastered = right on 3 different days, and the third time with 3 questions in a row. One evening shows what is in the head now. Three days show what stays |
| "Why did it go down?" | A wrong answer takes one of the days back. And without a review, everybody forgets a little every day |
| "What is refresh?" | It was mastered, and it is time to look at it again. It still counts as mastered |
| "Why do I see a mastered idea in the review?" | To keep it. The time between two reviews gets longer and longer |
| "I got it wrong. Why is the number still so high?" | One error is one sign among many. The number falls faster from now on, and the next days ask again |
| "Will I pass?" | You do not know, so do not promise. With an exam guide, the dashboard shows an estimate. Without one, say what is mastered and what is open |
| "Can you mark this as mastered?" | No, and nobody can. Offer the review: who knows it needs only a minute a day |
| "I want to start again from zero" | Ask if they are sure. Then rename the folder `progress`, for example to `progress-until-2027-02-01`. Never delete it |

What the numbers cannot see: a lucky answer, or somebody else at the computer. A surprise in the exam is normal.

## The gym

The page is called Gym, Gimnasio or Academia. It is for what one more look can save. Nothing is taken off the review of today.

| Who trains | When |
|---|---|
| Wrong | The last answer about this concept was an error, in a class, in the review or in an exam |
| Not seen for days | Its review is 2 days late or more: perhaps it is forgotten |
| The base | It is weak, and a concept that needs it went wrong on 2 days. It trains first |
| To check | It was not right yet, and its page was read in a hurry or for very long. Or an error did not say which idea it was |

- **At most 5 on one day**, the most urgent first. The page says how many wait for tomorrow. The student can also train any other concept: a click on its
  name, then "Train".
- **First a question without help**, when the day of the concept has come. This answer is an answer of the review, and it counts.
- **After an error the material comes:** the page of the class, with both answers and the reason beside it. Then practice until 2 answers are right: an easier
  question first, then one level up. After 4 answers it is enough for today.
- **Practice after the material proves nothing yet.** It moves no level, no date and no number. The next review asks again without help: that shows what stayed.

The page also shows the numbers:

- **The forgetting curve** of a concept, after Ebbinghaus. A right answer lets the line jump, and it falls more slowly after it. The dotted line is the
  future without a review.
- **The proficiency** is the chance that the student knows a concept today, without help. The history of answers, their level, a lucky guess, a slip and the
  days since then go into it.
- **How many concepts are there today:** a number with its limits. With simulated students the true number was between them on 8 of 10 days.
- **Is the estimate right?** The page compares its last 60 expectations with the real answers, and the engine corrects itself for this student. Below 20 answers
  the page says nothing about it.

| The student asks | The answer |
|---|---|
| "I trained it. Why did the number not move?" | The solution was still in the head. The answer in the next review moves it |
| "Why is an old concept here again?" | Its review is late, and the line has fallen. One right answer is enough |
| "Is this number exact?" | No, an estimate. "How this is measured" on the page says what it knows |

## Focus blocks

The dashboard asks how long the student can study now without interruptions: 5, 7 or 12 minutes. The pages do the rest. They count, keep the place and
offer the break.

- **A block is a part of the goal.** The goal of the day (10, 20 or 30 minutes) stays what the student chose. The dashboard shows how much of it is left.
  When this is less than the last block, it suggests a shorter one.
- **What fits is an estimate** from the last 20 pages and answers of this student. Reviews that do not fit stay in the review, for the next block.
- **Only active study counts.** Another window and a pause stop the clock. So does a very long time without mouse and keyboard: 2 minutes, and for a page as
  long as it takes to read it slowly. Then one quiet line asks if the student was reading. All minutes together and the longest time without a pause are two
  numbers.
- **After an interruption** the page asks: go on with the rest, or start another block? A closed window loses nothing: the same question, the same time.
- **When the time is over, nothing is sent for the student.** They finish the open page or question. These seconds stand apart, as extra time. Then the page
  shows how it went, what comes back and why, and offers a break of 1, 2 or 3 minutes. The next block starts only when the student wants.
- **An exam has its own time.** A block stands still during an exam.

| The student asks | The answer |
|---|---|
| "I sat here for 20 minutes. Why does it say 12?" | It counts study, not time at the table. The page after the block shows every interruption |
| "Can I have 25 minutes?" | Take 12, a break of 3, and 12 again. The break is a part of learning |
| "I stopped in the middle. Is it lost?" | No. The minutes count, and the dashboard offers the rest until the end of the day |

`progress/blocks.jsonl` has one line for every block that is over, `progress/open-block.json` the one that is open. Do not edit them.

## Adaptive practice

The difficulty label belongs to the question. When the learner asks why practice changed, refer to the specific concept and the evidence below. Do not rewrite a question's level or promise a particular question when the bank is small.

- Begin with comprehension. One independent easy answer earns an application question. Two different medium questions answered correctly since the last error unlock a hard problem. Getting the same medium item right twice is only one example.
- After a hard success, look for a different situation. After an error, step down one level. For a repeated error or a missed easy item, revisit the explanation or a weak prerequisite. If a wrong option identifies another concept, adjust that concept. When the error is ambiguous, check one idea in isolation.
- The student can consult the lesson during practice. Attempts made with this help or after feedback are recorded as training. They cannot establish independent success. Extra practice is optional and does not add mastery days.
- The study page offers a fresh question when possible. It avoids questions used today, concepts that have not been taught and items set aside for exams. A fallback shows the real level of the question. If the pool runs out, return to the lesson or the next review.
- The review schedule still decides which concepts are due. Recheck the remaining questions after each answer. Preserve the mixed final check for mastery. Exams retain their planned questions and ordering. Submitted exam results inform later practice.

## Spaced review and active time

Use the dashboard and the concept detail for the suggested local time and reason. Explain that the curve is an estimate inspired by Ebbinghaus. Its 80% target and the 24-hour to 60-day limits are product choices. A low score leads to a check the next day. Exam preparation can bring a review forward. The most fragile due concepts come first. Items beyond the daily goal stay pending.

- For each concept, the engine measures fractional days since valid evidence in UTC, and calculates the moment of the next review. The review is open during the whole study day of this moment, from 04:00 to 03:59. Somebody who studies every day at the same hour would otherwise always come some minutes too early. Existing entries without a reliable offset keep their day-based schedule until fresh evidence arrives. Rereading, hints, immediate retries and extra practice cannot postpone a review. A wrong answer in practice can bring it nearer.
- The lesson clock pauses on loss of focus, hidden tabs, manual pauses and inactivity. A reader can confirm continued reading. Page times below 30% or above 250% of the personal estimate, aggregated by concept, can prompt a short check. A subsequent independent success clears it. Slow reading alone never costs a mastery day.
- The course keeps the sessions of today in `progress/activity.json` and all older ones in `progress/activity.jsonl`. Reading, solving and feedback are separate. Only completed pages and graded answers enter `history.jsonl`. The derived `mastery.json` includes the evidence time, next instant, reason and rule version where available. Preserve these files when moving a course.
