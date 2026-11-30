# Use of AI in FAIRmorph

FAIRmorph is developed by one maintainer with the help of an AI coding assistant (Claude, by Anthropic). This page says what the assistant does, what it does not do, and what that means for users and contributors.

Until 28 November 2026, FAIRmorph was developed with the help of ChatGPT (OpenAI) instead; commits from that time carry no trailer. Code from that time was reworked where the specification required it; all of it is held to the same tests and checks as later code, and what they do not cover is stated in [chapter 9 of the specification](https://github.com/FAIRmorph/fairmorph-specification/blob/main/spec/09-quality-and-evidence.md).

## The product contains no AI

The Engine and the Workbench contain no AI model, call no AI service and send no data anywhere. FAIRmorph never interprets research data automatically: the meaning of a field – what a zero means, what an empty cell means, which unit a value has – is always stated and confirmed by a person, and every value FAIRmorph changes is recorded in the audit with its source location.

## What the assistant does

- drafts code, tests, documentation, the specification and release notes;
- reviews changes and runs checks;
- prepares pull requests on branches;
- drafts pull request descriptions, issues and comments on them.

The assistant has no GitHub account of its own. What it drafts for GitHub is written in the maintainer's voice and posted from the maintainer's account, on the maintainer's instruction and after the maintainer has confirmed the facts it states. Issues and comments drafted this way end with the note *Drafted with Claude, checked and posted by me.* Commits it contributed to carry the trailer `Co-Authored-By: Claude`; in this project that is most commits. GitHub therefore lists Claude among the contributors of the repositories; this does not mean that the assistant has access to them.

## What the assistant does not do

- It does not decide scientific meaning: field meanings, the meaning of zero and of missing values, and mappings to standards are decided by the maintainer or, in use, by the person who confirms them.
- It does not merge to `main` on its own. After the maintainer has reviewed and released a change, it may switch on GitHub's automatic merge for that pull request; GitHub then merges when every required check passes.
- It does not create releases or tags, or change repository settings, secrets or branch rules.
- It does not publish anything on its own.

## No vibe coding

Code is not accepted because it appears to work. The maintainer reads every change that the assistant or a person proposes, understands it and can explain it, and changes to behaviour come with the tests that show what they do. What the tests cover and what they do not is stated in [chapter 9 of the specification](https://github.com/FAIRmorph/fairmorph-specification/blob/main/spec/09-quality-and-evidence.md); the test runs of every pull request show their results on GitHub, with coverage where it is measured. Architecture is decided in the specification first – with context, rejected alternatives and consequences – and the code follows it. Claims about what FAIRmorph can do are backed by tests or a reproducible validation, not by the assistant's description. Where AI-drafted text describes data – such as the field descriptions in the CS-PHOC example rule file – this is stated in the record itself, together with the date of the maintainer's review.

## Automated updates

Two kinds of pull requests merge without the maintainer reading them, under fixed rules that a [workflow](https://github.com/FAIRmorph/.github/blob/main/.github/workflows/automerge.yml) checks on every pull request:

- **Follow-up updates by the FAIRmorph automation app.** When the maintainer has merged a change to the Engine, to the example in Validations or to the shared workflows in this repository, the app opens pull requests in the repositories that depend on it: the pinned Engine commit (`ENGINE_REVISION`), the copy of the example, or the reference to this repository, each together with the files generated from it. The change itself was reviewed and released in its own repository; the follow-up only moves the reference. Every commit must come from the app and every changed file must be on the repository's list; anything else switches the automatic merge off.
- **Dependabot updates of patch and minor versions**, at the earliest three days after their release. As in most projects, the maintainer does not read the code of these third-party releases; the waiting period and the required checks are the safeguard. Major versions wait for the maintainer.

Both merge only when every required check of the repository passes – for the Workbench, including the run of the bundled Engine through the example. They save manual merges of changes that need no human decision; every other change reaches `main` only after the maintainer has released it. The assistant drafts and maintains these rules; it does not merge.

## Data

- FAIRmorph itself transmits no data to the assistant or to any other service.
- During development the assistant works on the public repositories. They include published research data used for validation and as an example (CS-PHOC, CC0), which the assistant has read and analysed.
- Names and e-mail addresses of the maintainer and of contributors are part of the commit history; the assistant sees them as anyone who reads the history does.
- Unpublished research data are not part of the repositories. How data that researchers provide for tests in the funded development are kept away from the assistant will be set out before those tests begin.

## Licence and copyright

All contributions are licensed under the Apache License 2.0. Parts produced mainly by an AI may not be protected by copyright; this does not limit anyone's right to use, change or redistribute FAIRmorph under the licence.

## Contributing with AI tools

You may use AI tools for a contribution. If you do:

- say so in the pull request;
- make sure you understand and have tested what you submit – you are responsible for it;
- do not submit large generated changes without prior discussion, and do not post generated text in issues or reviews as your own assessment.

Contributing to FAIRmorph does not require any AI tool. The specification, the tests and the code are plain text and are the only reference.

## Why

FAIRmorph is maintained by one person. AI assistance makes it possible to keep code, tests, specification and documentation consistent at this size. The rules above keep decisions about meaning with people, and responsibility with the maintainer.
