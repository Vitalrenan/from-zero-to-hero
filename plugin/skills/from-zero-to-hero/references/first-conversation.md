# First conversation

Two short forms, about 2 minutes, in the language of the student.

**Never ask what the student has already said.** "I want to study these slides for my exam on 14 March" leaves only the
minutes. Everything known? Then there is no form 1: say in one line that you read the files now, and go on.

## Ask with a form

A question between other lines of text is easy to miss. So use the tool that opens a form with options: `AskUserQuestion` in
Claude Code (terminal, editor, desktop), or the tool for the same job in another app. It may have to be loaded first: look
for it with the tool search. **Only without such a tool, or when it fails, send the text version** below, alone and as the last thing
of your message.

- One call for each form, with all its questions. The tables below have the header, the question and the options. Take
  them as they stand, in this order: "Student" is no career, and it gives no scenes. A tool with other limits? Fewer options, the same questions.
- The form has its own field for another answer ("Other"). Do not add this option. Many answers here are typed there, so the options are
  examples. An example is no answer: never fill in one for the student.
- What the student must know stands **in the question**, because text above an open form can be hidden.
- Leave out what you know. Never open the same form twice.
- Form 1 closed without answers? Send its text version once. Form 2 closed? That is a "skip": say in one line that the examples stay
  neutral, and that they can tell you more at any time.

## Form 1: material, goal, time

For question 1, look at the folder that the student has open: the options are the files or folders in it that can be study material (4 at most,
the most likely first), and more than one can be chosen. No such file there, or an empty folder?
**It is still a form**, never text: take the question and the options of "No files in the folder" below. Only one file there? Its second option is
"Another file or folder", in the language of the student.

| Header | Question | Options (with the small text) |
|---|---|---|
| Material | What do you want to study? Another file or folder? Write where it is. | the files of the folder (more than one) |
| Goal | What is it for? For an exam with a date, write it: exam on 14 March. | Exam (no date yet) · School · Work · Curiosity |
| Time | How much time do you have a day? | 10 minutes · 20 minutes · 30 minutes |

| Header | Question | Options |
|---|---|---|
| Material | ¿Qué quieres estudiar? ¿Otro archivo o carpeta? Escribe dónde está. | los archivos de la carpeta (más de uno) |
| Objetivo | ¿Para qué es? Si es un examen con fecha, escríbela: examen el 14 de marzo. | Examen (sin fecha) · Escuela · Trabajo · Curiosidad |
| Tiempo | ¿Cuánto tiempo tienes al día? | 10 minutos · 20 minutos · 30 minutos |

| Header | Question | Options |
|---|---|---|
| Material | O que você quer estudar? Outro arquivo ou pasta? Escreva onde está. | os arquivos da pasta (mais de um) |
| Objetivo | Para que é? Se é prova com data marcada, escreva: prova em 14 de março. | Prova (sem data) · Escola · Trabalho · Curiosidade |
| Tempo | Quanto tempo você tem por dia? | 10 minutos · 20 minutos · 30 minutos |

**No files in the folder:** this row takes the place of "Material". Goal and time stay in the same form. One answer only.

| Header | Question | Options (with the small text) |
|---|---|---|
| Material | This folder has no study files yet. Where is your material? The course is made only from it. Do you know the folder? Write its address. | I'll copy it here (PDF, PowerPoint, Excel, Word, text or photos) · I'll send it in the chat (files, photos or text) · I have no material yet (we look at what you can use) |
| Material | Esta carpeta todavía no tiene archivos de estudio. ¿Dónde está tu material? El curso se hace solo con él. ¿Sabes la carpeta? Escribe su dirección. | Lo copio aquí (PDF, PowerPoint, Excel, Word, texto o fotos) · Lo envío por el chat (archivos, fotos o texto) · Todavía no tengo material (vemos qué puedes usar) |
| Material | Esta pasta ainda não tem arquivos de estudo. Onde está o seu material? O curso é feito só com ele. Sabe qual é a pasta? Escreva o endereço dela. | Vou copiar para esta pasta (PDF, PowerPoint, Excel, Word, texto ou fotos) · Vou mandar no chat (arquivos, fotos ou texto) · Ainda não tenho material (vemos o que você pode usar) |

After the answer: an address → look there and go on. Files that still have to come → one line that says what to do and to write "ready" when they
are there, then stop. No material yet → name 2 or 3 things that fit the subject, then stop. Goal and minutes are known now: do not ask again.

**Text version:**

```text
Let's go! Three quick questions first:

1. What do you want to study? Send me the files, or tell me the folder where they are
   (PDF, PowerPoint, Excel, Word, text or photos).
2. What for? An exam (on which date?), school, work or curiosity?
3. How much time a day? 10, 20 or 30 minutes?
```

```text
¡Vamos! Primero, tres preguntas rápidas:

1. ¿Qué quieres estudiar? Envíame los archivos o dime en qué carpeta están
   (PDF, PowerPoint, Excel, Word, texto o fotos).
2. ¿Para qué? ¿Un examen (¿qué día?), la escuela, el trabajo o curiosidad?
3. ¿Cuánto tiempo al día? ¿10, 20 o 30 minutos?
```

```text
Vamos lá! Primeiro, três perguntas rápidas:

1. O que você quer estudar? Mande os arquivos ou diga em que pasta eles estão
   (PDF, PowerPoint, Excel, Word, texto ou fotos).
2. Para quê? Prova (em que dia?), escola, trabalho ou curiosidade?
3. Quanto tempo por dia? 10, 20 ou 30 minutos?
```

- **Only a subject, no files?** The same form, with the row "No files in the folder". Material can be a book chapter, slides, notes, photos of a
  notebook, or a text in the chat. The reason: the course names the page behind every fact, so the student can check it. Do
  not write a course from memory, and do not make a course folder yet.
- **A text in the chat** is material, too. Save it word for word as `notes.txt` and use it like a file.
- **A date without a year** is the next one. "3/4" can be two days: repeat the date with the name of the month.
- **The minutes are the goal of a day.** How long one block of study is (5, 7 or 12 minutes) the dashboard asks by itself, every time. Do not ask it here.
- **An answer is missing?** Do not ask twice. Minutes: 20. Goal: curiosity. Say it, so the student can change it.

## Between the forms

1. First course on this computer: `setup <files>`. Something is missing? Say what it is for and give the link
   that it shows. The student installs it, never you. Then run `setup` again.
2. `new "<name>" --goal exam --exam-date 2027-03-14 --minutes 20 --files <files>`. The name is what the student calls it,
   with its accents and capital letters: "História", not "historia".
3. `extract --course <folder>`. It takes seconds, only PowerPoint and old Office files take longer.

Then open form 2 at once. Its first question starts with what you found, so the student sees that the files arrived.
Look at the images when the answer is there: a question between twenty steps of work is easy to miss.

## Form 2: the student

| Header | Question | Options |
|---|---|---|
| Career | I found 2 PDFs and 3 photos, 96 pages in English. Now about you, for some of the examples. What is your job, or your dream career? Only one. | Office manager · Chef · Teacher · Civil engineer |
| Hobbies | What are your favourite hobbies? 1 to 3. Not sure? Also: running, dancing, drawing, gardening, video games, chess, singing. | Football · Cooking · Travelling · Reading (more than one) |
| Home | In which city and country do you live? | London, United Kingdom · New York, USA · Toronto, Canada · I'd rather not say |
| Dream place | Which city and country would you like to visit or live in? | Paris, France · Tokyo, Japan · Rio de Janeiro, Brazil · None |

| Header | Question | Options |
|---|---|---|
| Profesión | Encontré 2 PDF y 3 fotos, 96 páginas en español. Ahora sobre ti, para algunos ejemplos. ¿Cuál es tu profesión actual o la de tus sueños? Solo una. | Gerencia administrativa · Chef de cocina · Docente · Ingeniería civil |
| Hobbies | ¿Cuáles son tus hobbies favoritos? De 1 a 3. ¿Dudas? También: correr, bailar, dibujar, jardinería, videojuegos, ajedrez, cantar. | Fútbol · Cocinar · Viajar · Leer (más de uno) |
| Dónde vives | ¿En qué ciudad y país vives? | Ciudad de México, México · Bogotá, Colombia · Madrid, España · Prefiero no decirlo |
| Destino | ¿Qué ciudad y país te gustaría visitar, o dónde te gustaría vivir? | París, Francia · Tokio, Japón · Nueva York, EE. UU. · Ninguno |

| Header | Question | Options |
|---|---|---|
| Profissão | Achei 2 PDFs e 3 fotos, 96 páginas em português. Agora sobre você, para alguns exemplos. Qual é a sua profissão atual ou a dos seus sonhos? Só uma. | Gerente administrativo · Chef de cozinha · Docente · Engenharia civil |
| Hobbies | Quais são os seus hobbies favoritos? De 1 a 3. Em dúvida? Também: correr, dançar, desenhar, jardinagem, videogame, xadrez, cantar. | Futebol · Cozinhar · Viajar · Ler (mais de um) |
| Onde vive | Em que cidade e país você vive? | São Paulo, Brasil · Rio de Janeiro, Brasil · Lisboa, Portugal · Prefiro não dizer |
| Destino | Que cidade e país você gostaria de visitar, ou onde gostaria de morar? | Paris, França · Tóquio, Japão · Nova York, EUA · Nenhum |

**Text version:**

```text
I found 2 PDFs and 3 photos: 96 pages in English. Now I would like to know you a little.
I use it for some of the examples:

A. What is your job, or your dream career? Only one.
   For example: office manager, chef, teacher, civil engineer
B. What are your favourite hobbies? (1 to 3)
   Not sure? 1 running, 2 football, 3 dancing, 4 cooking, 5 drawing, 6 gardening,
   7 video games, 8 chess, 9 travelling, 10 reading, 11 singing
C. In which city and country do you live?
D. Which city and country would you like to visit or live in?

Put a * after a hobby that you know well.
Or write "skip": then the examples are neutral.
```

```text
Encontré 2 PDF y 3 fotos: 96 páginas en español. Ahora quiero conocerte un poco.
Lo uso en algunos de los ejemplos:

A. ¿Cuál es tu profesión actual o la de tus sueños? Solo una.
   Por ejemplo: gerencia administrativa, chef de cocina, docente, ingeniería civil
B. ¿Cuáles son tus hobbies favoritos? (1 a 3)
   ¿No estás seguro? 1 correr, 2 fútbol, 3 bailar, 4 cocinar, 5 dibujar, 6 jardinería,
   7 videojuegos, 8 ajedrez, 9 viajar, 10 leer, 11 cantar
C. ¿En qué ciudad y país vives?
D. ¿Qué ciudad y país te gustaría visitar, o dónde te gustaría vivir?

Pon un * después del hobby que conoces bien.
O escribe «saltar»: entonces los ejemplos son neutros.
```

```text
Achei 2 PDFs e 3 fotos: 96 páginas em português. Agora quero conhecer você um pouco.
Uso isso em alguns dos exemplos:

A. Qual é a sua profissão atual ou a dos seus sonhos? Só uma.
   Por exemplo: gerente administrativo, chef de cozinha, docente, engenharia civil
B. Quais são os seus hobbies favoritos? (1 a 3)
   Em dúvida? 1 correr, 2 futebol, 3 dançar, 4 cozinhar, 5 desenhar, 6 jardinagem,
   7 videogame, 8 xadrez, 9 viajar, 10 ler, 11 cantar
C. Em que cidade e país você vive?
D. Que cidade e país você gostaria de visitar, ou onde gostaria de morar?

Ponha * depois do hobby que você conhece bem.
Ou escreva "pular": aí os exemplos ficam neutros.
```

Did `extract` ask for something? Then a third form right after this one, or one more line each in the text version:

| `extract` says | Ask the student |
|---|---|
| more than 100 pages in total | Which part first? Offer the parts from the `contents` line of `report.md` |
| two languages | Which one is for the course? |
| another language than English, Spanish, Portuguese | The course can only be in one of these three. Which one? |
| a file has a password, is damaged or has an unknown type | The file again, or as PDF. iPhone photos (HEIC): as JPG. As text, not in a form |
| the text of a photo is not readable | A new photo: near, straight, with light. As text, not in a form |

**Not sure about hobbies?** Offer some of these, or ask: What do you do on a free Sunday? What can you talk about for 10 minutes?

| Likes to | Hobbies |
|---|---|
| move | running, football, cycling, swimming, dancing, gym |
| make things | cooking, drawing, sewing, gardening, woodwork |
| play | video games, chess, board games, puzzles |
| discover | travelling, reading, photography, hiking |
| be with people | singing, barbecue with friends, volunteering |

- Too few answers are fine. Too many: take the ones with `*` first. Never ask a second time.
- Guess nothing about the student, also no gender. Portuguese and Spanish make this easy to get wrong: write "enfermagem"
  and not "enfermeira" until the student has used the word.
- A city without its country: add the country when only one is likely, and say it. Not sure? Leave the place out.
- The student has another course with a `profile.json`? Ask only "Same as last time?".

## The answers: profile.json

`deep` = with a `*`, or with details in their own words. `light` = everything else, also a chosen option. `detail` keeps what makes a
hobby special ("Italian food", "samba"). `lives` and `dream` are places: city and country. `theme` gives the course its icon: the `name`
of one hobby, written in exactly the same way, one with `*` first. No hobby? The career. Leave out what the student did not say.
Skipped: write `{}`, so nobody asks again.

```json
{
  "career": ["nurse"],
  "hobbies": [{"name": "cooking", "level": "deep", "detail": "Italian food"}, {"name": "travelling", "level": "light"}],
  "lives": ["Lima, Peru"],
  "dream": ["Kyoto, Japan"],
  "theme": "cooking"
}
```

Run `check course` after it. The answers stay in the folder of the course, on this computer.
