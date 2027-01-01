# From Zero to Hero

Turns your own study files into a course on your computer, and shows what you have really mastered. For any subject, in
English, Spanish and Brazilian Portuguese.

![The dashboard: every block is a concept, and it grows with every right day](images/dashboard.png)

## Install

```
/plugin install from-zero-to-hero --marketplace Vitalrenan/from-zero-to-hero
```

## How to use it

Open a folder with your files (PDF, slides, Word, Excel, notes, photos) in Claude Code and write, for example:

- "Help me study these files"
- "Quiero estudiar para el examen con estos apuntes"
- "O que devo revisar hoje?"

Claude asks a few short questions, shows a syllabus that you approve, and then writes the course module by module: classes
with diagrams, questions, exams, and a review for every day. What you got wrong, or have not seen for days, goes to the gym: the
material again, a few questions, and the forgetting curve of every concept. You study in focus blocks of 5, 7 or 12 minutes, with
a short break after each one. A concept counts as mastered only after you were right on several different days.

![A class page: a picture and few words](images/class.png)

![The gym: what went wrong, and the forgetting curve of a concept](images/gym.png)

![The result of an exam, with the next steps](images/exam.png)

## What you need

- Claude Code on a computer. The course opens in your browser, so the plugin is not made for the chat on claude.ai
- Python 3.10 or newer
- The Python packages `pypdfium2` (PDF), `Pillow` (pictures) and `openpyxl` (Excel), only if your files need them
- Optional: Microsoft Office or LibreOffice, for pictures of PowerPoint slides and for old Office files

It was tested on Windows. Mac, Linux and LibreOffice should work, but nobody has tried them yet.

## What it does on your computer

- **Runs its own Python scripts.** They are in `skills/from-zero-to-hero/scripts`, as readable source.
- **Writes in the folder of your course.** It copies your files there and never changes the originals. Temporary files go to
  the temporary folder of your computer.
- **Starts a small server and opens your browser.** The server listens on 127.0.0.1, so only your own computer can reach it.
  It runs until you close its window or Claude stops it.
- **Makes a file `Start studying` in the course folder.** Open it to study without Claude. It starts the newest installed
  version of this plugin.
- **Uses Office or LibreOffice in the background**, if you have it, to read slides and old files.
  Macros never run, and it closes only the programs that it started.
- **Installs nothing.** If a Python package is missing, Claude says which one and what it is for. You install it yourself:
  [how to do it](https://github.com/Vitalrenan/from-zero-to-hero#python-packages). Text files need no package.

## Your data

- The plugin has no account, no tracking and no server of its own. Its scripts send nothing to the internet.
- Claude reads your files and your answers to its questions to write the course, like everything else that you show Claude.
- In the course folder it saves copies of your files, the course, your goal and exam date, your answers, when and how long you study,
  and your progress. If you want personal examples, it also saves your career, your hobbies and your places. You can skip that question.
- All of it stays on your computer until you delete the course folder.

## Help

Questions and problems: https://github.com/Vitalrenan/from-zero-to-hero/issues

Licence: MIT. The font Recursive (SIL OFL) and the Tabler icons (MIT) have their licences in
`skills/from-zero-to-hero/assets/licences`.
