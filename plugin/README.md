# From Zero to Hero

Turns your own study files (PDF, slides, Word, Excel, notes, photos) into a course on your computer: a syllabus that you
approve, classes with diagrams, questions, exams, a review for every day, and a dashboard of what you have really mastered.
In English, Spanish and Brazilian Portuguese.

Open a folder with your files in Claude Code and write "help me study these files".

What it does on your computer:

- It runs its own Python scripts. Python 3.10 or newer is needed
- It writes only in the folder of your course
- It opens the course in your browser from a small server that only your computer can reach (127.0.0.1)
- It asks before it installs one of the Python packages `pypdfium2`, `Pillow` or `openpyxl`
- It sends nothing to other services. Claude reads your files to write the course

Licence: MIT. The font Recursive (SIL OFL) and the Tabler icons (MIT) have their licences in
`skills/from-zero-to-hero/assets/licences`.
