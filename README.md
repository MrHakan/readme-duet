<div align="center">

# README Duet

One README for people, one for AI agents.<br>
A skill that makes your coding agent write both, and check them.

[![Install](https://img.shields.io/badge/Install-e0a03a?style=for-the-badge)](#install)
[![Tests](https://img.shields.io/github/actions/workflow/status/MrHakan/readme-duet/test.yml?branch=main&style=for-the-badge&label=tests&color=1f2937)](https://github.com/MrHakan/readme-duet/actions/workflows/test.yml)

</div>

> **"Isn't that just `AGENTS.md`?"** No. `AGENTS.md` gives orders, `README-forAI.md` is a map.
>
> | | `AGENTS.md` | `README-forAI.md` |
> | --- | --- | --- |
> | Says | how to behave here: style, what to run, what not to touch | what is where: parts, task → file, generated files, traps |
> | Is read | by many coding agents by themselves, at the start of every session | only when needed, through a link in the README |
> | So it should be | short, because even a typo fix pays for every line | as complete as the project needs |
> | Helps | agents working inside the repository | those too, and agents that only look at it from outside to answer a question |
>
> Without a map, an agent lists folders, searches, and opens files until it has a picture of the project. With one, it reads one file and opens only what the task needs. [Deadlock Modkit's map](https://github.com/MrHakan/deadlock-modkit/blob/403df3c181c39835a8af854970434cb8f4aced16/README-forAI.md) is about 1,150 words for a repository of over 400 files.
>
> The two work together: one line in `AGENTS.md` points to the map. **You don't need this** for a project of a few files, or if your `AGENTS.md` already does the job and is still short.

![The two READMEs of Deadlock Modkit side by side: pictures and three install steps for people, tables of files and facts for AI agents](docs/images/pair.png)

People want to see what a project does and how to start it. An agent wants file paths, commands and the traps. One file for both gets too long for people and stays too vague for agents.

## Install

1. **Run this** in a terminal (it needs [Node.js](https://nodejs.org)) and pick your agents from the list:

   ```sh
   npx skills add MrHakan/readme-duet -g
   ```

2. **Open your project** in a new session of your agent.
3. **Ask for it:** *"Use readme-duet to write the READMEs for this repository."*

You get a branch or pull request with both files, and a short report of what moved, what was dropped and which pictures are still missing.

<details>
<summary>Install without npx: Claude Code, Codex, Hermes Agent</summary>

**Claude Code**, inside a session:

```text
/plugin marketplace add MrHakan/readme-duet
/plugin install readme-duet@readme-duet
```

**Codex:**

```sh
codex plugin marketplace add MrHakan/readme-duet
codex plugin add readme-duet@readme-duet
```

**Hermes Agent:**

```sh
hermes skills install MrHakan/readme-duet/skills/readme-duet
```

</details>

## What you get

### A README people read

A picture first, then a start in three steps, then one short section per part. Long but useful text moves to `docs/`.

![The top of Deadlock Modkit's README before and after: a table of long descriptions, then a picture and three install steps](docs/images/before-after.png)

<sub>[Before](https://github.com/MrHakan/deadlock-modkit/blob/0ef0677/README.md) and [after](https://github.com/MrHakan/deadlock-modkit/blob/403df3c181c39835a8af854970434cb8f4aced16/README.md), both in the repository's history.</sub>

### A README agents can work from

Which file to change for which task, which files are generated, the commands, the rules with their reasons, and the traps. [See a real one](https://github.com/MrHakan/deadlock-modkit/blob/403df3c181c39835a8af854970434cb8f4aced16/README-forAI.md).

### A checker

Finds broken links, pictures and headings, missing alt text, personal paths and tokens. It also works without an agent:

```console
$ python3 skills/readme-duet/scripts/check_readmes.py ../deadlock-modkit --online
README.md, README-forAI.md: 0 errors, 1 warnings, 8 web links opened
```

## More

- **Something is wrong?** [Open an issue](https://github.com/MrHakan/readme-duet/issues).
- **Want other rules?** They are all in [SKILL.md](skills/readme-duet/SKILL.md), in plain English.
- **Working on the code, or using an AI assistant?** [README-forAI.md](README-forAI.md)
- **License:** [MIT](LICENSE)
