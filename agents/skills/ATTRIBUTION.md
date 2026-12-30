# Skill attribution

Some skills in this directory adapt work from other repositories.

## cursor/plugins and backnotprop/pstack

Adapted from [cursor/plugins](https://github.com/cursor/plugins) `pstack` and its upstream [backnotprop/pstack](https://github.com/backnotprop/pstack), which are MIT licensed.

| Skill | Source |
|---|---|
| `arena` | https://github.com/cursor/plugins/blob/main/pstack/skills/arena/SKILL.md |
| `no-comments` | https://github.com/cursor/plugins/blob/main/pstack/skills/no-comments/SKILL.md |
| `stop-slop` (unslop rules) | https://github.com/cursor/plugins/blob/main/pstack/skills/unslop/SKILL.md |
| `swarm` | https://github.com/backnotprop/pstack/blob/main/skills/swarm/SKILL.md (commit `d164eec`; mirrored at `cursor/plugins/pstack/skills/swarm/SKILL.md`) |

## anthropics/skills

| Skill | Source | License |
|---|---|---|
| `doc-coauthoring` | https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md | Unverified (adapted) |
| `frontend-design` | https://github.com/anthropics/skills/tree/main/skills/frontend-design | Apache 2.0 (`LICENSE.txt` included) |

`frontend-design` is vendored verbatim under the Apache License 2.0 (see
`frontend-design/LICENSE.txt`).

The `doc-coauthoring` source folder ships no license file. The upstream README
states that many skills in the repository are Apache 2.0 and that the examples
are for demonstration, so the grant for `doc-coauthoring` is unverified. The
vendored copy is a rewritten adaptation with attribution, not a relicensed
redistribution.

## lingzhi227/agent-research-skills

Adapted from [lingzhi227/agent-research-skills](https://github.com/lingzhi227/agent-research-skills) at commit `9e6c085` into the `research` umbrella skill (`agents/skills/research/references/`), with emojis removed and paths generalized.

| Guide / Script | Source | License |
|---|---|---|
| `research/references/deep-research` | https://github.com/lingzhi227/agent-research-skills/tree/main/skills/deep-research | Unverified (no license file) |
| `research/references/github-research` | https://github.com/lingzhi227/agent-research-skills/tree/main/skills/github-research | Unverified (no license file) |
| `research/references/literature-review` | https://github.com/lingzhi227/agent-research-skills/tree/main/skills/literature-review | Unverified (no license file) |
| `research/references/literature-search` | https://github.com/lingzhi227/agent-research-skills/tree/main/skills/literature-search | Unverified (no license file) |
| `research/references/novelty-assessment` | https://github.com/lingzhi227/agent-research-skills/tree/main/skills/novelty-assessment (`scripts/novelty_check.py` from `skills/idea-generation/scripts/novelty_check.py`) | Unverified (no license file) |
| `research/references/paper-revision` | https://github.com/lingzhi227/agent-research-skills/tree/main/skills/paper-revision | Unverified (no license file) |
| `research/references/self-review` | https://github.com/lingzhi227/agent-research-skills/tree/main/skills/self-review | Unverified (no license file) |

The upstream repository ships no `LICENSE` file and GitHub reports no license metadata, so the license grant is unverified. Each guide retains attribution to its upstream source path.

## License

MIT License

Copyright (c) 2026 Lauren Tan

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
