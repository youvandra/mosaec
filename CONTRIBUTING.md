# Contributing to Mosaec

Mosaec holds other people's coins in accounts with no keys, so every change is reviewed as if it moves
funds. This guide follows the [`librustzcash` style guides](https://github.com/zcash/librustzcash/blob/main/CONTRIBUTING.md#styleguides),
adapted to a NEAR contract workspace and a TypeScript monorepo.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Asking a Question](#asking-a-question)
- [Reporting a Vulnerability](#reporting-a-vulnerability)
- [Reporting a Bug](#reporting-a-bug)
- [Suggesting an Enhancement](#suggesting-an-enhancement)
- [Development Setup](#development-setup)
- [Styleguides](#styleguides)
  - [Git Usage](#git-usage)
  - [Merge Workflow](#merge-workflow)
  - [Branch History](#branch-history)
  - [Pull Request Review](#pull-request-review)
  - [Commit Messages](#commit-messages)
  - [Coding Style](#coding-style)
  - [Contract Changes](#contract-changes)

## Code of Conduct

Everyone taking part in this project is expected to follow the
[Zcash Code of Conduct](https://github.com/zcash/zcash/blob/master/code_of_conduct.md) and the
[ZCG Communication Guidelines](https://forum.zcashcommunity.com/t/zcg-communication-guidelines/44284).
Report unacceptable behaviour to security@mosaec.finance.

## Asking a Question

Read the [README](README.md) and [`docs/architecture.md`](docs/architecture.md) first: the pack state
machine, every flow, the invariants and the threat model are written there. Then search the
[issues](https://github.com/youvandra/mosaec/issues). If neither answers it, open an issue with the
context, the network (testnet or mainnet), and the pack or transaction involved.

## Reporting a Vulnerability

Never report a security issue in a public issue, pull request or forum post. Follow
[`SECURITY.md`](SECURITY.md): email security@mosaec.finance and keep the report private until a fix is
released.

## Reporting a Bug

Before filing:

- Check the bug is not a refusal working as designed. Every refusal has an error code (`E_STATE`,
  `E_PENDING`, `E_GRACE` and so on) listed in `contracts/shared/src` and `packages/domain`.
- Search the existing issues.
- Collect the network, the pack id, the transaction hashes, the app or SDK version, and what you
  expected against what happened.

A good report has steps someone else can follow to reproduce it. Bugs without a way to reproduce
them are labelled `needs-repro` and wait for one.

## Suggesting an Enhancement

Open an issue that states the problem first, then the proposed change. Changes to the contracts are
held to a higher bar: show which invariant or threat-model row the change touches and how it stays
true.

> **Legal notice.** By contributing you confirm you wrote the content, have the right to submit it,
> and agree that it is released under the project's [MIT license](LICENSE).

## Development Setup

See [Run Locally](README.md#run-locally). Before opening a pull request, run:

```sh
pnpm lint
pnpm typecheck
pnpm test

cd contracts
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test --workspace
cargo test -p mosaec-tests --features sandbox -- --test-threads 4
```

`pnpm install` points git at `.githooks`; the pre-push hook needs [gitleaks](https://github.com/gitleaks/gitleaks).

## Styleguides

### Git Usage

`main` is always deployable to testnet. Mainnet deploys are cut from tags of the form
`<contract>-v<version>` (for example `registry-v0.1.0`), pointing at the commit that was built and
deployed. A live registry is never upgraded in place; a new version deploys at a new account
(`v1.mosaec.near`), as described in `docs/architecture.md` §2.

### Merge Workflow

- Pull requests land on `main` by rebase-merge, the only merge method the repository allows, so each
  commit of a pull request arrives on `main` as written and keeps its own message. That is why every
  commit must stand on its own (see [Branch History](#branch-history)): there is no merge commit or
  squash to hide a broken step.
- Branch from `main`. Name the branch `<stage>/<type>/<topic>`, for example `s1/feat/desk-collect`.
- Keep a large change reviewable by stacking pull requests: each one branches from and targets the
  branch of the one before it. When an earlier one changes, rebase the later ones on it in order.
- If `main` moves and causes a conflict, rebase the pull request onto the new `main` and update each
  commit that needs it.

### Branch History

- Each commit is one discrete semantic change, and each commit builds and passes the tests, unless
  its message says plainly that it does not and what remains.
- A bug fix comes with a test that fails without it. Where practical, add that test in its own commit
  before the fix.
- A change to a contract's behaviour, a public SDK call or an error code updates the docs that
  describe it (`docs/architecture.md`, `README.md`, the error catalog) in the same pull request.
- Public Rust items and exported TypeScript functions carry complete doc comments.
- No "work in progress" or "fix review comment" commits in the final history. Fold review fixes into
  the commit they belong to; [`git revise`](https://github.com/mystor/git-revise) makes this easy.
- Open the pull request as a Draft and mark it Ready for Review once CI is green.

### Pull Request Review

- Before anyone reviews, the author may rebase and force-push freely.
- A reviewer who wants the branch left alone adds the `S-please-do-not-rebase` label. While it is
  there, the author adds commits instead of force-pushing.
- When the author force-pushes after a review, they post a comment with a compare link between the
  old and new tips. A conflict rebase and a review-fix push go in separate force-pushes, each with
  its own link.
- The author resolves each review thread their change addresses; a reviewer reopens it if the
  resolution falls short.
- Contract changes need a second reviewer who did not write them.

### Commit Messages

- Subject: `[S<n>] <type>(<scope>): <summary>`, under about 120 characters, for example
  `[S1] fix(registry): refuse a fill while the Title is pending`. CI checks pull request titles
  against this pattern (`scripts/check-pr-text.sh`). Types: `feat`, `fix`, `refactor`, `perf`,
  `test`, `docs`, `build`, `ci`, `chore`, `style`, `ui`.
- The body explains why the change is needed. A trivial change, such as an accepted review
  suggestion, may skip it.
- Every author of a commit is named with a `Co-Authored-By:` trailer.

### Coding Style

- Rust: `cargo fmt` and `cargo clippy -D warnings`, with the toolchain pinned in
  `contracts/rust-toolchain.toml`. No `unwrap` or `expect` on a path reachable from a contract call;
  return a typed error from `contracts/shared` instead.
- TypeScript: ESLint and Prettier with the shared config in `packages/config`, zero warnings.
- Copy in the web app follows the house rules in
  [`.github/pull_request_template.md`](.github/pull_request_template.md).

### Contract Changes

The contracts follow one rule (architecture §3): check with read-only calls, decide in a single
value-returning callback, then deliver with idempotent promises anyone can retry. A change to
`contracts/` must:

- keep every invariant in architecture §6 and say in the pull request which ones it touches;
- add or update the named test for any threat-model row it affects (architecture §7);
- pass the sandbox flows against the pinned verifier bytes in `contracts/res`;
- keep the pack free of any call that registers a key (`scripts/check-wasm-imports.py`);
- update measured gas and storage constants in `contracts/shared/src/constants.rs` when they move.
