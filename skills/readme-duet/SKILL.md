---
name: readme-duet
description: Writes or refreshes a repository's README as two files - a short README.md with pictures for the people who use the project, and a dense README-forAI.md, a map for the AI agents that research the repository or work on its code. Use when asked to write, rewrite, shorten, update or improve a README, to add screenshots to one, or to document a repository for AI agents.
license: MIT
metadata:
  author: MrHakan
  version: "1.1.0"
---

# README duet

Write two files, because the two readers need different things:

| File | Reader | Holds |
| --- | --- | --- |
| `README.md` | someone who wants to use the project | pictures, short plain sentences, a quick start |
| `README-forAI.md` | an agent that has a question about the repository or a change to make | a map: exact, searchable facts, so it opens the right file instead of all of them |

- If the user asked for one of them, write only that one.
- Keep the language of the existing README unless the user wants another. If there are translated copies (`README.tr.md`), update them too or name them in the report.
- If both files already exist, don't start over. Find what changed since they were last edited (`git log -1 --format=%h -- README.md`, then `git diff --stat <commit>..HEAD`) and update those parts.

A finished pair to compare with: [README.md](https://github.com/MrHakan/deadlock-modkit/blob/403df3c181c39835a8af854970434cb8f4aced16/README.md) and [README-forAI.md](https://github.com/MrHakan/deadlock-modkit/blob/403df3c181c39835a8af854970434cb8f4aced16/README-forAI.md) of a game modkit. Take the structure from it, not the wording.

## 1. Study the repository

- Read the README, `docs/`, the latest release notes, the CI files and the package manifests.
- List every part a user can touch: the main program, but also its command line tools, web pages, plugins and libraries.
- Run `git grep -n -i readme`. Look for scripts that rewrite the README, manifests that publish it, and links to its headings (`README.md#install`). Update them together with the README, or they break.
- Take commands, file names, versions and download links from the code and the latest release. The old README may be wrong.
- To confirm a command, run it only if it is safe to repeat: help, tests, builds. Read release, deploy, publish and migration commands in the code instead of running them.

## 2. Get the pictures

Aim for one per part, made from the current version:

| Part | Show |
| --- | --- |
| App, game or web page | a screenshot of it in use, with content in it |
| Command line tool | a real command and its real output, as a terminal picture or a code block |
| Library | a short code sample and the result it gives |
| API or service | one request and its real response |

- If you can't run a part, use a real picture from the repository or its issues. If it is old, say so in a small note under it and ask the user for a new one.
- Never present a mockup or a generated picture as a screenshot.
- Look at each picture for user names, file paths, tokens and e-mail addresses before you add it.
- Save them in `docs/images/` under clear names and give each one alt text that says what it shows.

## 3. Write README.md

In this order:

1. Icon if there is one, name, one or two short sentences on what it does for the reader, and the main button: download, install or open.
2. One large picture of the project at work.
3. The quick start, in at most three numbered steps if possible. Each step says what to get, what to press or type, and what happens then.
4. The one or two problems a new user will really meet, such as the Windows warning for unsigned programs.
5. A heading for each part, with one or two sentences, its picture and a link to its full guide.
6. At the end: where to report a problem, the link to `README-forAI.md`, credits and the license.

Rules:

- Use everyday words and short sentences. Code structure, build steps and internals go to `README-forAI.md`.
- Make the quick start fit how the project ships: a `releases/latest/download/<file>` link for a program, one install command for a package, the address for a website. A link to a fixed version goes stale.
- Don't delete long but useful text. Move it to `docs/` and link it.
- Keep badges to the few a user acts on, such as download and version.
- If a package registry also shows the README (`readme` in `pyproject.toml`, for example), use full `https://` addresses for pictures and links, because relative ones may not work there.

## 4. Write README-forAI.md

It is not a second `AGENTS.md`. That file gives orders and many agents load it in every session, so it has to stay short. This one is opened only when needed and says what is where. Say so at the top, because readers mix them up:

```markdown
# README for AI agents

A map of this repository, so that you can open the right file without reading all of them. It holds facts, not instructions. People should read [README.md](README.md).
```

If the repository has an `AGENTS.md` or `CLAUDE.md`, add "Instructions are in [AGENTS.md](AGENTS.md)."

No other introduction and no pictures. Use tables, lists and commands that can be copied. Write the sections this repository has something to say in:

| Section | Holds |
| --- | --- |
| Facts | what the project does and does not do, in a sentence or two; project, command and package names; languages and supported versions; license; default branch; CI |
| Parts | each part: its code, the file it ships as, its guide |
| Where to change what | task → files |
| Generated files | files not to edit by hand, and the command that writes each one |
| Commands | test, build, run, refresh data |
| Rules the code depends on | what breaks something when ignored, and why |
| Releases | the steps, and what runs by itself |
| Traps | what has gone wrong before and is not obvious from the code |
| Documentation style | what goes in which README, where the pictures are |

- Every line must be something you checked in the code, the history or a run. Leave out what you are not sure of.
- Leave out what an agent sees at a glance, such as a plain folder listing. Rules, reasons and traps are worth the most.
- No passwords, tokens or private information.

Agents don't open `README-forAI.md` by themselves; many load `AGENTS.md` or `CLAUDE.md`. If the repository has such a file, leave its instructions there, don't repeat them, and add one line to it that points to `README-forAI.md`. If it has none, suggest that in the report instead of adding one.

## 5. Check and deliver

Run the checker that comes with this skill (Python 3.9 or newer, nothing to install):

```sh
python3 <this skill's folder>/scripts/check_readmes.py <repository> --online
```

It finds broken links, pictures and headings, letter case that only works on your computer, git-ignored files, missing alt text, personal paths and tokens. It also lists the paths in `README-forAI.md` that are not in the repository. Fix every error. Read every warning and fix it or know why it is fine.

It can't judge the rest, so check yourself:

- Every fact from the old README is still somewhere: in one of the two files, in `docs/`, or on a short list of things you dropped on purpose.
- The rendered page looks right, pictures included.
- The project's own tests pass. Run them once.

Then open a branch and a pull request. Push to the default branch only if the user asked for that.

## 6. Report

Keep it short: links to the two files, what moved to `docs/`, what you dropped, what you could not test, and which pictures you need from the user.
