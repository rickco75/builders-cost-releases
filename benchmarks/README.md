# Construction benchmark feed

`current.json` contains separate dated editions for North Georgia / Southeast and the U.S. The starting ranges were transcribed from the supplied 2026 custom-home guide. The original report links have not yet been identified.

The daily workflow checks the original report for each market configured in `sources.json`. A null entry keeps that market on its published edition. Each source needs its HTTPS `url`, public display `name`, a `datePattern` with an ISO `asOf` capture, and `tierPatterns` for `basic`, `midRange` and `luxury`. Each tier pattern must capture `low`, `high` and the optional `plus` sign from the correct regional column. Patterns operate on normalized visible HTML or plain text. Verify them against the original report before enabling a source.

A complete new observation updates that market's revision. Missing tables, ambiguous values or an older date preserve the last good edition and flag the workflow. Git history retains previously published editions.
