# The ten rules

Read this the first time you use `debloat-this-pr` in a session. Each rule has three parts: what the slop looks like, the test that separates it from the real thing, and the fix. The test matters most. Every pattern here is sometimes right, and the job is to remove it only when it is not.

The question behind all ten is the KISS question: what is the simplest code that does exactly this? Anything the PR adds beyond that is a candidate.

## 1. Comments that narrate the code

**Looks like.** A comment that says what the next line says. `# increment the counter` above `count += 1`. `# Step 3: validate input`. A docstring on a three-line function that repeats its name and its type hints. A block comment that summarises the function body in prose. "Helper function to..." Section banners like `# ===== Utilities =====` in a 40-line file.

**Test.** Delete the comment and read the code. Did you lose anything you could not get back from the code itself in five seconds? If not, it is narration.

**Keep.** A comment that says why, not what. A link to the issue, spec or paper. A warning about a non-obvious constraint ("the API returns 200 on auth failure"). A docstring on a public function that other people call, when the repo documents its public surface that way.

**Fix.** Delete the comment. If a docstring held one real sentence inside three padding sentences, keep the one.

## 2. Defensive checks against impossible states

**Looks like.** `if x is None` on a value that cannot be None here. Re-validating arguments that a typed signature already constrains. `try/except` around code that cannot raise. `isinstance` checks inside a function that only one caller calls with one type. Checking that a list is a list. A guard clause for a condition the caller already guaranteed two lines up.

**Test.** Name the input or state that makes this branch run. Trace it from a real caller. If you cannot produce one, the branch is dead.

**Keep.** Checks at a trust boundary: user input, network, files, anything deserialised. Checks the repo's own convention requires (some codebases validate at every public function and that is their call). Invariants that are cheap and that document a real contract.

**Fix.** Remove the check and the branch. If the branch had an error message that documented a real contract, move one line of it to a comment or an assert, whichever the repo uses.

## 3. Abstraction used once

**Looks like.** A helper function with one call site, whose body is three lines. A class with one method and no state. A base class with one subclass. A `_build_x()` that only `x()` calls. A constant defined for a value used once. A "manager", "handler", "service" or "factory" that wraps one call. A new module for one function.

**Test.** Count the call sites in the whole repo, not just the diff. One call site and no state to hold: inline it. Two call sites: usually still inline it, unless the body is long. The exception is a name that explains a magic expression better than a comment would.

**Keep.** A function extracted because it is tested on its own and the test is worth having. A seam the repo already uses for mocking. An extraction that the next PR in a named series will reuse, when the user says so.

**Fix.** Inline the body at the call site. Delete the helper, its docstring and its import. Re-read the call site; often the inlined code is shorter than the call was.

## 4. Speculative options and extension points

**Looks like.** A parameter with a default that no caller overrides. `**kwargs` passed through to nothing in particular. A `strategy` or `mode` argument with one value. An interface or protocol with one implementation. A config dict for two settings. A plugin registry with one plugin. `enabled=True` flags. A return value nobody reads.

**Test.** Grep for callers that pass it. None pass it, or all pass the same value: it is speculative. "Someone might need it" is not a caller.

**Keep.** Options a public API already promised in docs or a changelog. Options the user tells you a named follow-up needs. Options that a test exercises for a real reason.

**Fix.** Remove the parameter and hard-code the one value in the body. Collapse the interface into its one implementation. Delete the registry and call the one thing.

## 5. Reinvented helpers

**Looks like.** A `chunk()`, `flatten()`, `retry()`, `slugify()`, `deep_merge()`, `parse_bool()` or date formatter written fresh, when the repo, its framework, or the standard library already has one. A hand-rolled HTTP wrapper next to the one the repo uses. A second logger setup. A second config loader.

**Test.** Search the repo for the function name and for the behaviour. Search the standard library and the repo's existing dependencies. If an existing one does the job, the new one is a duplicate. Do not add a dependency to replace it; that is a different trade.

**Keep.** A local version that differs in a way the PR needs and that the existing one cannot be made to do. Say what the difference is in the finding.

**Fix.** Replace calls with the existing helper. Delete the new one and its tests, if the tests only tested the duplicate.

## 6. Log and print spam

**Looks like.** A log line before and after every call. `logger.info("Starting...")` / `logger.info("Done.")`. Emoji in log messages. `print()` left in library code. Logging the full payload at info level. Progress narration in a function that takes milliseconds. Debug logs promoted to info.

**Test.** Who reads this line, and what do they do when they see it? If there is no answer, it is spam. One log line at the boundary of an operation, with the identifier someone would search for, is usually the whole need.

**Keep.** Logs at the level and in the format the repo already uses, at points where the repo already logs. Error logs with context. Audit logs the domain requires.

**Fix.** Delete the line. Where a function had five, keep at most one, at the repo's level, with the useful identifier in it.

## 7. Verbose names and redundant type noise

**Looks like.** `user_data_dictionary` for `users`. `result_value`, `temp_list`, `final_output`. `is_valid_flag`. Type hints on locals the type checker already infers, in a repo that does not annotate locals. `Optional[X] = None` where the parameter is never None. A `Dict[str, Any]` that hides a real shape. Docstring `:param x: the x`.

**Test.** Would a reader of this codebase know what the shorter name means from context? Does the repo annotate this kind of thing? Match the repo. Verbosity above the repo's norm is slop; verbosity at the norm is the norm.

**Keep.** Names the repo's conventions ask for. Annotations the repo uses consistently. A long name for something that is genuinely confusing.

**Fix.** Rename to match surrounding code. Drop annotations the repo does not use. Replace `Any` with the real shape if you can see it in the code; otherwise leave it, that is a different job.

## 8. Swallowed errors and fallbacks that hide failure

**Looks like.** `except Exception: pass`. `except Exception: return None`. `except Exception as e: logger.warning(e)` with execution continuing as if nothing happened. A default value that masks a missing config key. A retry loop with no limit or no backoff. A fallback to a hard-coded value when a lookup fails. `.get(key, {})` chains that make a missing key look like an empty result.

**Test.** When this error happens in production, what does the user or operator see? If the answer is "nothing, and the data is wrong", the handler hides a failure. This is the one rule where the fix can change behaviour, so be careful: removing the handler lets the error surface, which is almost always the right thing, but it is a change.

**Keep.** Handlers that recover for real: a documented retry policy, a fallback the product spec names, cleanup in `finally`. Handlers at the top of a loop or a server that convert an exception into a logged failure for one item and continue, when the repo does that on purpose.

**Fix.** Remove the handler and let the error raise. If the user wants the error converted, convert it to the repo's own error type with the context attached, and do not continue past it. Put the behaviour change in the finding so the user approves it with eyes open.

## 9. Tests that test nothing, and docs nobody asked for

**Looks like.** A test that mocks the function under test. A test that asserts a constant equals itself. A test for a trivial getter. Ten parametrised cases that all take the same branch. Fixtures that build a world for a test that uses one field. `assert result is not None` as the only assertion. Snapshot tests of generated output nobody reviews. Also: a new `IMPLEMENTATION_SUMMARY.md`, `CHANGES.md`, `NOTES.md` or a README paragraph that narrates the PR. Changelog entries in a repo without a changelog.

**Test.** For a test: break the code on purpose, in your head or for real. Does the test fail? If no, it is not a test. For docs: did the repo have this kind of file before, and will anyone read it after the PR merges? A PR description is where the PR's story goes.

**Keep.** Tests that fail when the code is wrong. Docs in a format and place the repo already uses, that describe the system rather than the PR.

**Fix.** Delete the test, or rewrite it to assert on the real result if the case is worth having. Delete the summary files. Move anything useful from them into the PR description, and say so in the report.

## 10. Out-of-scope churn

**Looks like.** Reformatting of lines the PR did not otherwise touch. Renames unrelated to the change. Import reordering across the file. A dependency bump that rode along. Trailing whitespace fixes in other files. Moved files. "While I was here" refactors. Commented-out code left behind. Unused imports the PR added. Dead branches the PR made dead and did not remove. `TODO` comments for work the PR could have done in two lines.

**Test.** Does this hunk serve the change in the PR title? If the PR description does not need it to explain itself, it is churn. Churn makes the reviewer read more and makes the blame history lie.

**Keep.** Formatting the repo's formatter forces, when the PR touched the line anyway. A rename the change genuinely requires. A dependency the change genuinely needs.

**Fix.** Revert the hunk to the base version. Delete commented-out code, unused imports and dead branches outright. Turn a two-line `TODO` into the two lines. For a bigger out-of-scope improvement that is actually good, tell the user it belongs in its own PR.

## Reading the diff with these in hand

Go in this order, it saves time:

1. Rule 10 first, so you stop reading churn.
2. Rules 1, 6, 7 next. They are mechanical and shrink the diff fast.
3. Rules 2, 3, 4, 5. These need the surrounding files.
4. Rule 9 on the test files.
5. Rule 8 last, with the behaviour-change flag on each finding.

A hunk can hit more than one rule. Record it once under the rule whose fix removes the most.
