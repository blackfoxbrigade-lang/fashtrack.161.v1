# WWAM independent assessment brief

Status — request prepared. No external review, certification or intake authorization is implied.

## Application or request for quotation

The World Wide Authoritarianism Monitor is an open-source public research project documenting threats to democratic institutions, including restrictions on journalism. Reporters and civil society researchers may face serious harm if their identities, research subjects or unpublished notes are disclosed. We want independent evidence about the safeguards and limits of the software before considering private intake.

We request an independent assessment of the public research site and local editorial workflow, followed by one verification of fixes. Our immediate question is whether users can reliably distinguish private working files from shareable review copies, including during recovery and error handling. A second question concerns the operational safeguards needed for future hosted intake. No such service is deployed.

Please identify the reviewers, their experience protecting journalists and civil society users, any conflicts or subcontractors, time required, earliest availability, data-handling terms and any funding conditions. For commercial proposals quote a capped CAD price including one retest, list taxes and separate any optional design work. Explain what may be made public and when. Please propose a confidential channel for the assessment before exchanging any nonpublic information.

## Boundaries to agree in writing

* Public repository — https://github.com/blackfoxbrigade-lang/fashtrack.161.v1
* Freeze a reviewed Git commit, built site artifact digest, data release ID and dependency inventory at kickoff. Record any differences between the approved candidate and production. Review changes since that commit separately.
* Review source, configuration and a disposable local fixture using fictional data. Exclude live service testing, third-party infrastructure, other users, production credentials and real submissions. This brief does not authorize live testing.
* Review GitHub Actions permissions, dependency provenance and audit exceptions, release integrity, service worker caching, public data rendering, browser storage, downloads, consent language, offline behaviour and file handling. Include the [local contributor procedure](CONTRIBUTOR_REVIEW.md).
* Map applicable [OWASP ASVS 5.0.0](https://asvs.owasp.org/) Level 2 requirements by versioned ID. Explain exclusions, label untested items and add risk-specific checks for high-risk contributors. Cover editorial operations separately.
* Ask for a named technical lead, a private findings report with severity and evidence, an agreed remediation window, a retest against a specified commit and a shareable dated scope statement. Agree before engagement on disclosure timing, incident escalation, destruction of working copies and who may receive each deliverable.
* Assess the public site and confidential intake separately. Record each decision, reviewer, unresolved risk, accountable owner, expiry and triggers for re-review privately. No automatic approval. Do not advertise a certification based on a test report.

## Evidence checklist

Collect CI and deployment run URLs, test counts including skips, dependency audit exceptions, the signed scope, date and artifact IDs. Include SECURITY.md, docs/PRIVACY.md and the public data restore procedure in docs/RUNBOOK.md. Keep names, unpublished findings, contributor files and keys outside Git and CI. The owner of a fix must not sign off on their own independent retest.

## Proposed controls before hosted intake

These are acceptance criteria for a future service. None is a claim about an existing hosted inbox.

| Responsible role | Decision and evidence required |
|---|---|
| Operator | Separate public publishing from restricted intake. Document hosting location, processors, minimum metadata and a tested way to suspend intake. Never route submissions to public issues or CI. |
| Access administrator | Named accounts with phishing-resistant MFA. Reviewers see assigned cases only. A separate editor approves publication. Demonstrate revocation, session termination and denial after reassignment using synthetic cases. |
| Privacy lead | Define purpose and permitted recipients. Record separate, affirmative choices for review, attribution and publication. Demonstrate withdrawal before release. Document limits on withdrawal after public distribution. |
| Records owner | Set retention limits before collecting anything. Cover rejected material, working copies, access logs and backup expiry. Document exceptions and verify deletion across restores. |
| Recovery owner | Separate key custody from backups. Define recovery time and acceptable loss. Restore a synthetic case in isolation and reconcile access grants and deletion records before reopening. |
| Incident lead | Rehearse the response below. Agree on a confidential contact route, alternate owner and notification decision process. |
| Independent reviewer | Review the actual hosted design and implementation separately. Require retest of fixes and a new decision before enabling intake. |

## Incident rehearsal

Use a fictional case where a reviewer receives the wrong workspace. Stop transfers and publication, designate a lead and record the time and affected scope without copying private material into tickets. Restrict access, revoke available grants and request containment from the recipient. Assume copies already downloaded may persist. Changing a key cannot recall a file and key already shared.

Preserve minimum necessary evidence with restricted access. Assess contributor safety before choosing a contact route. Obtain appropriate privacy advice on notification obligations. Document actions and decisions privately. Rehearse restoration and deletion on synthetic data, verify permissions and require a second person to approve resumption. Record corrective actions and repeat the exercise after material changes.
