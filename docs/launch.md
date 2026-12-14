# Launch kit

Copy-paste posts. Post on a **Tuesday or Wednesday, 14:00–16:00 CET** (morning US Eastern). Add the site link and the issue search link (`https://github.com/Wa6m/unexport/issues?q=is%3Aissue+is%3Aopen+label%3Aextractor`).

---

## Show HN

**Title:** Show HN: Unexport – turn app data exports into clean Markdown

**Text:**
Every service lets you "download your data" and almost all of them hand back a zip of proprietary JSON. I got tired of writing one-off scripts every time, so I built a small CLI where each app is one ~60-line extractor: WhatsApp chats, ChatGPT conversations, Telegram, Google Keep, Instagram DMs, X posts today.

`unexport convert <file|folder|zip> -o out` → one `.md` per item with JSON frontmatter, a `manifest.jsonl`, and an index README. Stdlib only, runs locally, nothing uploaded.

It's designed so adding your own app takes an evening: `unexport new-extractor <name>` scaffolds the file, test and fixture dir. 30+ apps are open as issues with a spec. Contributions welcome, especially your own app's export.

GitHub: https://github.com/Wa6m/unexport

---

## r/selfhosted

**Title:** unexport — I built a local tool that turns "download your data" zips into clean Markdown + JSON (one extractor per app, contributors welcome)

Body: pain point first. "Raise your hand if you've ever downloaded your WhatsApp/ChatGPT/Instagram data and gotten a folder of JSON you can't read." Explain output, local-only, anonymizer for safe fixtures. List supported apps. "Missing your app? Every one of these is a good first issue: [wanted list]."

---

## r/Python

**Title:** unexport: one 60-line module per app export, stdlib only — looking for first-time contributors

Body: architecture focus (registry + `Item`, one extractor per file, pytest fixture pipeline, generator command). Mention 6 built-in extractors and that adding one is a single file. Ask for feedback on the plugin API and invite PRs.

---

## Country/localised angle

Post in r/france, r/de, r/italy, r/spain, r/brasil, r/india, r/japanlife... with the localised angle:

**Title (FR):** unexport — convertis tes exports WhatsApp / ChatGPT / Instagram en Markdown lisible (outil local, open source)

Body: mention that locale-specific export quirks (French "Auteur", Android vs iOS chat format) are exactly the bugs you need people to report or fix with a fixture. Each country's users bring their own locale to the fixture corpus.

---

## r/privacy

**Title:** Local tool to liberate your app exports (no server, no deps) + `anonymize` command to share safe fixtures

Lead with: runs offline, zero dependencies, `unexport anonymize` scrubs emails/phones/IPs/tokens before you share a sample. Ask what export format should be supported next.

---

## Short posts (X, Mastodon, Bluesky, Discord)

> Every app lets you download your data. None of them let you read it.
> unexport turns those zips into clean Markdown + JSON, locally, stdlib only.
> One extractor per app — adding yours takes an evening.
> https://github.com/Wa6m/unexport

---

## Follow-up cadence

- Day 0: publish, post Show HN + 2 subreddits.
- Day 1–2: answer every comment; merge first PRs same day.
- Day 3: post in 2 more communities with "first PRs merged" screenshot.
- Week 2: add 5 new issues for the most-requested apps; post a "who wants to add X?" thread.
- Every merged PR: thank the contributor in the PR comment, add them to README via the contributors workflow.
