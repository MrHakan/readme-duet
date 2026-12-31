# README for AI agents

A map of this repository, so that you can open the right file without reading all of them. It holds facts, not instructions. People should read [README.md](README.md).

## Facts

- Project: README Duet, an agent skill in the [Agent Skills](https://agentskills.io/specification) format. The repository, the skill, the plugin and the marketplace are all called `readme-duet`.
- Languages: Markdown and Python 3.9+ (standard library only).
- Default branch: `main`. Every push to it and every pull request runs `.github/workflows/test.yml` on Ubuntu 24.04 (Python 3.9; newer images do not have it) and Windows (latest Python 3).

## Parts

| Part | Files |
| --- | --- |
| The skill: what the agent is told to do | `skills/readme-duet/SKILL.md` |
| The checker the skill runs | `skills/readme-duet/scripts/check_readmes.py` |
| Codex listing | `skills/readme-duet/agents/openai.yaml` |
| Claude Code plugin and marketplace | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` |
| Tests of the checker | `tests/test_check_readmes.py` |

## Where to change what

| Task | Place |
| --- | --- |
| Section order and rules of the two READMEs | `SKILL.md`, steps 3 and 4 |
| How `README-forAI.md` differs from an AGENTS.md | the box at the top of `README.md`, and `SKILL.md`, step 4 |
| When agents pick the skill up | `description` in the front matter of `SKILL.md` |
| Which paths, e-mails and tokens are reported | `SECRETS`, `HOME`, `HOME_OK`, `EMAIL_OK` in `check_readmes.py` |
| How headings become link targets | `anchors()` in `check_readmes.py` |
| Word limit for `README.md` | `MAX_WORDS` in `check_readmes.py` |

## Commands

```sh
python3 -m unittest discover -s tests -v                              # test
python3 skills/readme-duet/scripts/check_readmes.py .                 # check this repository
python3 skills/readme-duet/scripts/check_readmes.py . --online        # and open its web links
```

Exit codes of the checker: 0 no errors (warnings allowed), 1 errors, 2 wrong usage or no README found.

## Rules the code depends on

- `name` in `SKILL.md` must equal its folder name, or the skill is not valid.
- The entry name in `marketplace.json` must equal `name` in `plugin.json`, or installing the plugin by name fails.
- Only the skill folder is installed. Anything `SKILL.md` needs at run time must be inside `skills/readme-duet/`.
- The checker uses the standard library only, runs on Python 3.9 and changes nothing. Agents run it on other people's repositories.
- It never prints a token it finds, only the line number. A test covers this.
- `anchors()` follows GitHub's rules, not those of other Markdown sites.
- The whole `SKILL.md` is loaded into the agent's context each time it is used. Keep it short.

## Releases

There are no release files; installs come from `main`. For a new version, change `version` in both `.claude-plugin/plugin.json` and the front matter of `SKILL.md`.

## Traps

- macOS and Windows ignore letter case in file names, GitHub does not. The checker therefore compares with the list from `git ls-files`, not with the disk.
- A 403, 429 or timeout from a website is a warning, because sites block scripts. Only 404 and 410 are errors.
- Paths in `README-forAI.md` that are not in the repository are a warning, because build results and paths on the user's computer are normal there.
- `hermes skills install` scans the skill folder and blocks it on one finding of level HIGH. An exclamation mark right before a backtick counts as a hidden shell command, also inside a regular expression, so `CODE_SPAN` writes the backtick as a character class. The `git ls-files` call is listed as MEDIUM, which does not block.
- Headings that contain badges or HTML entities can get a slightly different id on GitHub than in `anchors()`.

## Documentation style

- This repository follows its own skill: `README.md` for people, facts here.
- `docs/images/` holds real captures of [Deadlock Modkit](https://github.com/MrHakan/deadlock-modkit)'s README pages on GitHub, at commits `0ef0677` (before) and `403df3c` (after). The word counts are from `wc -w`.
