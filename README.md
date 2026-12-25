### TL;DR

- Check a small Markdown inventory against explicit case and forbidden-term rules, keeping source URLs and line positions with every finding.
- Exclude supported top-level fences and balanced same-line backtick spans while leaving the original source files unchanged.
- Record unclosed fences and unsuccessful observations as review items instead of turning uncertain input into a clean result.
- Run the original offline examples before collecting documentation with your own service access.

A product name can be correct in a code identifier and inconsistent in the paragraph immediately below it. A useful documentation check needs a precise rule and enough context for an editor to judge the result.

This repository applies a local glossary to saved Markdown observations. It reports literal matches, preferred wording and source positions. It does not rewrite the document or decide whether a term is appropriate in every context.

The optional collector uses the [Nstdata Crawl Python SDK](https://docs.nstdata.io/docs/sdks/python/overview) to request Markdown. Glossary validation, code exclusions and findings are implemented by the project. The included Meadow documentation and product names are fictional original examples.

## Inspect three editorial findings

The offline example reports three wording findings and two separate review records.

Use Python 3.10 or later and run from the repository root:

```bash
python3 lint.py demo --out runs/demo
```

The observed result is:

```text
{"mode": "demo", "findings": 3, "review_records": 2, "page_states": {"review": 1, "checked": 1, "not_checked": 1}}
Report: runs/demo/report.md
```

Open the committed [finding table](examples/demo/report.md) and [detailed report](examples/demo/report.json) to inspect the same output without an API key. The fixture contains inconsistent product capitalization and two retired terms. Matching strings inside the supported code regions are excluded.

One page ends with an intentionally unclosed fence. Another observation represents a failed page request. Those cases remain visible as review records. The demo returns `0` when its intentional workflow completes; the findings have not been reclassified as passes.

## Express editorial decisions in a small glossary

[glossary.json](glossary.json) defines the literal rules independently of the scanner.

Each rule has an `id`, `kind`, `term` and `preferred` string. Rule IDs must be distinct. The example accepts one to 30 rules, with nonempty single-line strings up to 150 characters.

A `forbidden` rule finds a case-insensitive literal term and proposes the configured replacement. A `case` rule uses the term itself as its canonical preferred spelling, then reports matches whose exact capitalization differs.

The scanner escapes rule text before constructing a regular expression. Rule strings therefore describe literal terms, not executable patterns. Python's [regular-expression reference](https://docs.python.org/3.12/library/re.html) documents the escaping and case-insensitive matching primitives used by the implementation.

Matches use non-word boundaries around the complete configured term. A rule for a retired noun does not automatically match its longer inflected form. Add another explicit rule when your editorial policy needs that coverage. The tool is a terminology check, rather than a grammatical or semantic rewriting system.

## Keep supported code regions out of prose checks

The scanner masks supported code spans while preserving the original line and column positions.

Top-level fences can use backticks or tildes, with up to three leading spaces. The closing delimiter must use the same marker character and at least the opening length. A shorter marker inside the block remains code. Opening, body and closing lines all count toward `fenced_lines_skipped`.

Balanced backtick spans are excluded only when their matching delimiters occur on the same line. Multiple-backtick delimiters can contain a shorter literal backtick. An unmatched inline delimiter remains ordinary checked text.

The [CommonMark specification](https://spec.commonmark.org/0.31.2/#code-spans) describes a broader Markdown grammar. This scanner deliberately supports a smaller surface. Multiline inline spans, indented code, nested container syntax, HTML blocks and link destinations do not receive a complete Markdown interpretation. They can therefore generate findings that require editorial dismissal.

An unclosed recognized fence masks the remaining lines and adds an `unclosed_fence` review item naming its opening line. The result does not claim that the rest of the page was checked as prose.

## Read findings as source-linked suggestions

Each finding includes the observation number, URL, recorded capture time, one-based line and column, rule ID and literal matched text.

The `end_column` is inclusive. The report also stores the preferred string and a bounded source context. Columns count Python characters in the captured Markdown; they are not screen pixels or encoded-byte offsets.

Line endings and source files are not rewritten. The scanner masks text only for matching, then reads its diagnostic text from the original line. A reviewer can find the same span in the supplied Markdown and decide whether to apply the suggestion.

The report preserves page states separately. `checked` means the supported scanner completed for that observation. `review` means it also found an unsupported boundary such as an unclosed fence. `not_checked` means no accepted source body was available. A zero-finding page can still need review.

## Recheck a saved documentation observation

Saved-input mode pairs a manifest with the Markdown files it names.

The [fixture manifest](fixtures/pages.json) records each URL, timestamp, format, task outcome, HTTP status, truncation flag and relative file path. Sources must be distinct within one inventory. Paths must stay inside the manifest directory, and both the manifest and each body are limited to 2 MiB.

Only completed tasks with explicit success, a known 2xx target status, explicit non-truncation and nonempty Markdown are scanned. Missing content and unsuccessful observations become review records. Unknown metadata is not silently treated as complete.

The following command repeats the example as a normal check. It exits with `2` because findings and review records remain:

```bash
python3 lint.py check --manifest fixtures/pages.json --glossary glossary.json --out runs/recheck
```

Choose a new directory for every run. Existing output directories are refused, and the tool stops if a single page would exceed its 1,000-finding limit rather than silently dropping the excess.

## Read your own approved documentation

Online collection needs the pinned SDK, authorized source pages and your own Crawl API access.

Installation and the local checks were executed, including the actual installed SDK reading an original loopback HTTP response. A request using valid service credentials has not been executed for this article.

These environment setup commands are for macOS and Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Edit [urls.txt](urls.txt) with at most 20 final, direct-return documentation URLs you are permitted to collect. Export `NSTDATA_API_TOKEN` in the same terminal. The collector reads the environment directly; a `.env` file alone is not loaded.

The following request uses the live service and consumes credits. It remains unverified with valid credentials; begin with one approved page and inspect its saved observation:

```bash
python collect.py --urls urls.txt --out captures/first
python lint.py check --manifest captures/first/pages.json --glossary glossary.json --out runs/first
```

The [SDK content guide](https://github.com/nstdata-ai/crawl-py/blob/main/docs/guide.md) explains direct and referenced Markdown. The collector reads content while its client is open, retains safe error categories and processes explicit URLs sequentially. It does not automatically submit a failed or uncertain request again.

## Maintain the rule set with original regression cases

A glossary change should be checked against examples that represent both intended findings and allowed usage.

```bash
python -m unittest discover -s tests -v
```

The suite checks code exclusions, exact positions, capitalization, substring boundaries, output preservation and real SDK transport. Its local HTTP fixtures use fictional data and need permission to bind a loopback port, rather than a production key.

Review findings before changing published documentation. Keep rules small enough that their editorial purpose is easy to explain, and retain deliberate exceptions in your review process.

## FAQ

**Q: Does this tool automatically replace terms?**

No. It reports literal matches and configured preferred wording so an editor can decide what to change.

**Q: Can the demo run without API access?**

Yes. The offline scanner uses the Python standard library. Install the SDK for collection and its HTTP contract tests.

**Q: Are all Markdown code constructs excluded?**

No. Only the documented top-level fences and balanced same-line backtick spans are excluded.

**Q: Why can zero findings still produce review records?**

An unsuccessful observation or unclosed fence limits what was checked. Those gaps remain separate from wording findings.

**Q: Can the glossary contain regular expressions?**

Rules are literal strings. The implementation escapes them and applies its documented word-boundary policy.

**Q: What should supply the source inventory?**

Use documentation you maintain or are authorized to inspect. Keep the list explicit and review context before applying any suggestion.
