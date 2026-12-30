# Compared with enterprise standards

State of 29 December 2026. This is our own comparison with published standards. **It is not a certificate, and nobody from outside has checked it.** The lab is built for one engineer on one computer, so some requirements for shared services do not apply. That is said where it is the case.

| Meaning | |
|---|---|
| **Met** | It is built and tested |
| **Partly** | It is built, with the limit named beside it |
| **Your decision** | Only the owner can settle it. The list is [at the end](#decisions-only-the-owner-can-make) |
| **Does not apply** | With the reason |

## Security of language model applications

Standard: [OWASP Top 10 for LLM applications, 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/).

| Risk | State | What the lab does |
|---|---|---|
| 01 Prompt injection | Partly | Models here cannot start anything, so a hidden instruction can spoil an answer but not act. The assistant and the AI judge are told that documents are material, not orders. No filter can rule injection out |
| 02 Sensitive information disclosure | Met | Everything stays on this computer, unless you use an outside service or agree to a cloud run. An experiment marked local only is never sent to a service and stays out of Git. Data is checked for common private patterns |
| 03 Excessive agency | Met | No model gets tools. The assistant only drafts, and a person accepts every file |
| 04 Supply chain | Partly | Package versions are fixed with fingerprints, known problems are checked at every push, and models from Hugging Face are kept with their exact version and fingerprint. Three known problems in packages are left open, each with a reason in [start.sh](../../start.sh) |
| 05 Data and model poisoning | Partly | Originals are fingerprinted, foreign model code is refused, and test questions cannot be used for training. Nobody can prove that a public model was trained honestly |
| 06 Unbounded consumption | Met | One model job at a time, limits on answer length and memory, and a list stops after three failures in a row |
| 07 Misinformation | Met | Every score shows its uncertainty, and drafts are marked as drafts |
| 08 Hidden context exposure | Met | Every instruction a model gets is visible in Chat. There are no secrets in prompts |
| 09 Vector and embedding weaknesses | Does not apply | There is no vector database. Document lookup searches words |
| 10 Improper output handling | Met | Answers are shown as text and never run as code |

## The application itself

| Requirement | State | What the lab does |
|---|---|---|
| Not reachable from the network | Met | Accepts connections from this computer only, and refuses requests from other websites |
| Secrets | Met | Keys are encrypted by Windows, never shown again and never logged. GitHub blocks known kinds of keys before they are published |
| Files from outside | Met | Programs and weight files are refused as uploads. A saved experiment is unpacked only inside its own folder |
| Accounts, roles, record of who did what | Does not apply | One person on one computer. Needed before the lab is ever shared on a server |
| Encrypted drive | Your decision | The lab stores data as plain files. BitLocker protects them if the computer is stolen |

## Software supply chain

| Requirement | State | What the lab does |
|---|---|---|
| Fixed versions | Met | `uv.lock` and `package-lock.json`. Build steps on GitHub are fixed to exact versions and can only read |
| Parts list of the lab | Met | `./start.sh parts` writes [CycloneDX](https://cyclonedx.org/) lists |
| Parts list and card for every model | Met | On the page of each model |
| Automatic tests | Met | On Windows and Linux at every push |
| [SLSA 1.2](https://slsa.dev/spec/v1.2/build-track-basics) build level | Level 0 | The lab is built where it runs, which is what level 0 is for. Level 1 begins to matter when finished packages are handed out |
| Way to report a security problem | Partly | [SECURITY.md](../../SECURITY.md). The private channel on GitHub is not switched on |
| List of changes | Met | [CHANGELOG.md](../../CHANGELOG.md) |
| Licence | Your decision | There is none, so nobody else may use the code, although everybody can read it |

## Managing AI risk

Frameworks: [NIST AI 600-1](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf) for generative AI, and ISO/IEC 42001. NIST publishes [a table that connects its framework with ISO/IEC 42001](https://airc.nist.gov/docs/NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf). The four parts below are those of the NIST framework.

| Part | What helps with it here | What is up to you |
|---|---|---|
| Govern | Rules for agents, a record of who checked which file | Who is responsible, and which uses are allowed |
| Map | Every experiment states its question, its use and its limits | Who could be harmed by a wrong answer |
| Measure | Tests with uncertainty, a judge that must pass an exam, checks after compression | Which score is good enough |
| Manage | Targets written down first, verdicts, originals to go back to | The decision to use a model |

ISO/IEC 42001 certifies organizations, not programs. The lab can supply evidence. It cannot make anyone compliant.

## Reliability

| Requirement | State | What the lab does |
|---|---|---|
| Recovery after a crash, a power failure or a full drive | Met | [Architecture, section 11](../ARCHITECTURE.md#11-many-things-at-once) |
| Backup and restore | Partly | Experiments go to a zip and back. Models are named, not included. Nothing runs by itself, so make it a habit |
| Repeatable results | Partly | Fixed seeds, versions, settings and data fingerprints. Graphics cards can still give slightly different numbers |
| Upgrades | Partly | `./start.sh setup` installs the tested versions. PyTorch stays at 2.10 until the training tools were tested with a newer one |

## Accessibility

Standard: [WCAG 2.2](https://www.w3.org/TR/WCAG22/), level AA.

| Requirement | State | What was checked |
|---|---|---|
| Automatic check | Met | axe-core found no problems on the main pages at desktop size, including the new ones |
| Keyboard and screen reader | Partly | Controls have names and can be reached with the keyboard. The Visualizer's drag and drop has buttons beside it. Nobody who uses a screen reader has tried the lab |

An automatic check finds only part of all problems.

## Decisions only the owner can make

| Decision | Why it matters | Where |
|---|---|---|
| Should the project stay public? | Everybody can read it now, with the data and documents of every experiment that was pushed. An experiment marked local only stays out of Git | GitHub, Settings, General |
| Which licence? | Without one, nobody may legally use it | A `LICENSE` file |
| Private reports of security problems | Today a finder could only write in public | GitHub, Settings, Advanced Security |
| Automatic updates for unsafe packages | Off today | The same page |
| Protect the main branch | A mistake could overwrite its history | GitHub, Settings, Branches |
