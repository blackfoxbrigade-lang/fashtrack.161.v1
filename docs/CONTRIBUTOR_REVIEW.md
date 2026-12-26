# Contributor review and verification

**Local pilot only. Private intake is closed. Independent review is pending.** There is no WWAM inbox, identity check, delivery service or recovery service. Use invented examples during qualification. Do not put manuscripts, private findings or keys in repository issues, logs or screenshots.

## Rehearse the exchange

1. In Research Desk → Write with evidence, create a fictional draft. Check notes and references for sensitive material. Download the encrypted review. Save the review key separately. The author field and workspace are omitted. Free text, references and notes can identify people.
2. On a second trusted device use Restore with the review key. Verify the draft, then clear the review key. For a real exchange the parties would need to verify each other and agree on separate authenticated channels for files and keys.
3. In Editorial review, select a recommendation, enter comments and download encrypted feedback. Save the new feedback key separately. The earlier review key cannot open the response. Avoid identifying information in comments.
4. Open the matching manuscript, enter the feedback key and check the response file. Changes to the title, abstract, body, notes or source list require a fresh match. The author and workspace are outside that check. A match establishes neither reviewer identity nor approval to publish.
5. Clear keys, close the page and remove test downloads and copies according to the agreed retention policy. Clearing a field does not erase browser memory, backups, clipboard history or downloaded files. Plain text export remains available for non-sensitive work.

## Scope for an independent reviewer

Use a clean checkout of the exact candidate commit and a temporary browser profile. Record the commit, dependency versions, browser, operating system and test date. Review the desk HTML, desk module, service worker, release workflow, dependencies and hosting boundaries. Reproduce the CI browser job from .github/workflows/ci.yml on synthetic material. Review the results separately from the implementer's report.

| Control | Evidence required |
|---|---|
| Local processing | Verify network and storage activity from loading through import, editing, export and closing. Distinguish public dataset fetches from review actions. |
| File boundaries | Confirm the reviewer copy omits author and workspace. Confirm the return file includes only format, decision, comments and content digest after decryption. |
| Interoperability | Check browser and Node round trips, wrong key handling, content changes, Unicode, plain text compatibility and cancellation. |
| Key lifecycle | Verify key separation, visibility, clear controls, error behaviour and how files are handled on shared systems. |
| Dependencies | Review pip-audit output including exclusions and optional packages. Recheck Pillow CVE-2026-137940 and remove the exclusion when the patched dependency can be installed and tested. |
| Operational readiness | Document responsible operators, access revocation, consent, retention, deletion, incident handling and recovery before considering hosted intake. |

The automated scenario uses a synthetic manuscript and Chromium with service workers blocked. It checks page requests during the return exchange after loading. It cannot assess a compromised host, browser extensions, recipient conduct, metadata exposure or reviewer identity. Anyone with the file and key can read it and create another response.

## Decision record

The independent reviewer should deliver a private report identifying their independence, reviewed commit, scope exclusions, evidence, findings, owners, remediation and retest results. Record a dated decision and the residual risks accepted by the operator. A new hosted intake service requires its own architecture and deployment assessment. Passing CI grants no permission to accept sensitive submissions.

## Personal recovery drill

Use fictional notes and sources. Download an encrypted workspace and keep the workspace key apart from the file. Verify that an unrelated key leaves unsaved text unchanged. Restore with the workspace key on a trusted test device. Compare author, draft, citations, private notes and saved searches. Confirm the selected release separately because the archive may change. The workspace excludes review feedback and keys. Clear the key fields and dispose of test downloads when done.

Never give a reviewer the personal recovery file. For the independent review request and operational controls see the [assessment brief](INDEPENDENT_ASSESSMENT.md).
