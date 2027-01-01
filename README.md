# From Zero to Hero

[![Install on skills.sh](https://img.shields.io/badge/skills.sh-Install-18181b)](https://www.skills.sh/vitalrenan/from-zero-to-hero/from-zero-to-hero)

**Turn your own files into a course, and see what you have really mastered.**

A skill for [Claude Code](https://code.claude.com). Give it your slides, a PDF, notes or photos of a whiteboard, on any
subject. It makes classes with diagrams, questions, exams and a dashboard that opens in your browser.

![The dashboard: every block is a concept, and it grows with every right day](docs/dashboard.png)

## Install

Choose one installation method. If you already use the Claude Code plugin, keep it.

### Standalone skill via [skills.sh](https://www.skills.sh/docs)

With Node.js and Git installed, run this in a terminal. The `-g` option makes the skill available
in every study folder for your user account.

```sh
npx skills add Vitalrenan/from-zero-to-hero --skill from-zero-to-hero -a claude-code -g --copy
```

### Claude Code plugin

In Claude Code:

```
/plugin marketplace add Vitalrenan/from-zero-to-hero
/plugin install from-zero-to-hero@from-zero-to-hero
```

### Start studying

Open a folder with your study files in Claude Code and try this prompt.

> Help me study these files

or *"Ayúdame a estudiar para el examen"*, or *"Me ajude a estudar para a prova"*.

## What you get

1. **Two short forms.** What do you study, what for, and how much time do you have each day?
2. **A syllabus.** You say yes, or what to change, before anything else is written.
3. **Classes.** Step through illustrated examples, enlarge them or see all steps together. Follow decisions in branching diagrams.
   One idea on each page: a picture and few words. Some examples come from your job, your hobbies or your city.
4. **Questions and exams.** Each question shows its difficulty. After answering, you can try another question chosen for that concept or revisit the lesson. Corrections can illustrate your mistake. After an exam you see what to read again.
5. **A review every day.** 10, 20 or 30 minutes, with what you are about to forget.
6. **The gym.** What you got wrong, and what you have not seen for days, trains here: the material again, then a few questions. The forgetting curve of every
   concept shows how likely you still know it, and the page checks its own estimate against your answers.
7. **Focus blocks.** Only 5, 7 or 12 minutes free? Choose, and the page shows what fits. It counts only real study, keeps your place when
   somebody interrupts you, and offers a short break at the end.

A concept counts as mastered only after you were right on several different days.

| A class | The gym |
|---|---|
| ![A class page with a bar chart](docs/class.png) | ![The gym: what went wrong, and the forgetting curve of a concept](docs/gym.png) |
| **An exam result** | **The journey** |
| ![The result of an exam, with the next steps](docs/exam.png) | ![The journey: the way from the first concept to the goal](docs/journey.png) |

After a module is ready, you study without Claude: open `Start studying` in the folder of your course. This needs no internet.

## What you need

- Claude Code on your computer. The skill opens a course in your browser, so it is not made for the chat on claude.ai
- [Python](https://www.python.org/downloads/) 3.10 or newer
- The Python packages `pypdfium2`, `Pillow` and `openpyxl`, if your files need them: see [Python packages](#python-packages)
- Only for pictures from PowerPoint and for old Office files: Microsoft Office or LibreOffice (free)

### Python packages

Text files (`.txt`, `.md`, `.csv`) need no package. For other files you install the packages once, yourself. The skill never installs anything.

| Your files | Package |
|---|---|
| PDF, PowerPoint | `pypdfium2` and `Pillow` |
| Word, photos | `Pillow` |
| Excel | `openpyxl` |
| Slides and old Office files, read with Microsoft Office on Windows | also `pywin32` |

Open a terminal and run this line with the packages that you need:

```
python -m pip install pypdfium2 Pillow openpyxl
```

On Mac and Linux write `python3`. You have more than one Python? Claude shows the path of the one that it uses: write this path in quotation marks
instead of `python` (in PowerShell with `&` and a space before it). Then tell Claude that you are ready.

A course uses the language of your files: English, Spanish or Brazilian Portuguese.

## Good to know

- **Your files.** Claude reads them to write the course, so their content goes to Claude like everything else you show it.
  The skill sends nothing to any other place. The course, your answers and your progress stay in your folder.
- **Usage.** Writing a course is a lot of work for Claude and uses a good part of your plan. It is written module by module,
  so you can start with the first one and stop at any time. Studying uses nothing.
- **Mistakes.** Every page and question names the page of your file it comes from. Something looks wrong? Mark it in the
  course, then ask Claude to correct it.
- **Tested on Windows only.** Mac, Linux and LibreOffice should work, but nobody has tried them yet. Please open an issue
  and say how it went.
- **Files of others.** Slides and books often have a copyright. Do not share a course made from them.

## Update and remove

Use the same method you chose when installing. Your course files and progress stay in your folder.
The `Start studying` shortcut needs the skill or plugin to remain installed.

### Standalone skill via skills.sh

Run `npx skills update from-zero-to-hero -g` to update.
To uninstall, run `npx skills remove from-zero-to-hero -a claude-code -g`.

### Claude Code plugin

**Update.** Run both lines in a terminal. The first one gets the list of versions, the second one the new version:

```
claude plugin marketplace update from-zero-to-hero
claude plugin update from-zero-to-hero@from-zero-to-hero
```

Or in Claude Code: open `/plugin`, go to the tab **Marketplaces**, select `from-zero-to-hero` and choose **Update marketplace**.
Then start Claude Code again. Close the window of an open course, too, and open `Start studying` again.

**Remove.** In Claude Code:

```
/plugin uninstall from-zero-to-hero@from-zero-to-hero
```

## For developers

- Claude Code installs `plugin/` as a plugin. The Skills CLI installs only `plugin/skills/from-zero-to-hero/`.
- `python tests/run.py` runs all tests
- [dev/README.md](dev/README.md) explains the tools, [CHANGES.md](CHANGES.md) what is new, [dev/design.md](dev/design.md) the look
- New version: change the number in `plugin/.claude-plugin/plugin.json` and in `VERSION` in `mastery.py`

## Licence and thanks

[MIT](LICENSE). The font [Recursive](https://github.com/arrowtype/recursive) has the SIL Open Font License, the
[Tabler icons](https://github.com/tabler/tabler-icons) the MIT licence. The look learned from the site
[Designed to Scale](https://designed-to-scale.vercel.app).
