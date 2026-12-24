# Research operations

## Public research

The Desk groups party names by country and source identifier. The ParlGov cutoff describes the most recent archived row across the edition. Individual countries can end earlier. Updated editions automatically include historical additions. A missing key holds the previous edition for reconciliation. Inspect the import log and the archive changes field before interpreting a revision.

Source counts describe coverage. Shared underlying records can create apparent agreement. A statutory reference does not rate a government. The corporate example describes filed significant control only. Disclosures cover particular reporting periods and do not establish ownership or political influence.

## Private workflow trial

Use synthetic manuscripts for qualification. On a trusted single-operator machine with Python 3.11+, work from a private encrypted directory outside all synced or published folders. Keep the database, role tokens and keys out of source control. The operator can access the database directly. Application roles do not provide isolation from the operator.

From the repository, run these commands with a private absolute database path. Initialization displays the three role tokens once. Use a private terminal without recording and store the tokens separately. Use the Desk protected review download. Never put its decryption key in the queue.

```sh
python3 scripts/editorial.py "$PRIVATE/queue.db" init
python3 scripts/editorial.py "$PRIVATE/queue.db" submit --file "$PRIVATE/wwam-protected.json"
python3 scripts/editorial.py "$PRIVATE/queue.db" queue
python3 scripts/editorial.py "$PRIVATE/queue.db" read --packet 1 --file "$PRIVATE/review.json"
python3 scripts/editorial.py "$PRIVATE/queue.db" recommend --packet 1
python3 scripts/editorial.py "$PRIVATE/queue.db" accept --packet 1
```

Use the author token for submission. Reviewers can list and retrieve encrypted packets, then recommend or return pending work. Editors can list and retrieve packets, then accept or return recommendations. Verify decryption in the Desk before recommending. Acceptance records a local decision only. No publication or online account service is enabled. Before remote operation, require individual authentication, token rotation and revocation, independent access review, abuse controls, retention policy and tested recovery.

## Off-site research subset

On a separate Linux archive host with Python 3.11+, place the checkout at ~/wwam. Create ~/wwam-archive on persistent storage. The timer downloads the public research subset listed below. It does not back up drafts, full news history or editorial data.

```sh
mkdir -p ~/.config/systemd/user ~/wwam-archive
cp ~/wwam/ops/wwam-snapshot.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now wwam-snapshot.timer
systemctl --user list-timers wwam-snapshot.timer
journalctl --user -u wwam-snapshot.service
```

The user manager must be running for scheduled work. Check failures and retain printed fingerprints on separate storage. A second capture of the same UTC day fails without overwriting. Monitor disk space. No automated deletion is performed.

For a recovery drill, copy a dated directory to a fresh location and run the following with the independently recorded fingerprint. Inspect the restored data before use. A matching digest establishes consistency with the saved release, not the publisher's identity.

```sh
python3 ~/wwam/scripts/research_snapshot.py "$RESTORED" --verify "$FINGERPRINT"
```

## Beta qualification checks

Record the release ID and UTC time for each assessment. The 30-day collection target requires at least 713 of 720 completed hours with runs and no unknown hours. Check the live site and publication health separately.

Use two independent reviewers for the same frozen batch. A third reviewer can label the same blind batch independently. Pass the third decisions file as the fourth file argument to scripts/score_reviews.py. Only disputed or unclear pairs use that decision. Check complete, unpaired and needs_review before interpreting scores. Language counters use the pipeline language tag, with unknown for older rows. Reviewer codes do not establish identity or independence. Report language coverage and sample limitations alongside results.

Expanded snapshots also include legislation, leaders, sources, health, countries, events and the review sample when listed by the manifest. Use --legacy only with --verify for old four-file snapshots. Record a successful restore on independent storage before claiming disaster recovery.

The relationship view displays selected source statements. Multi-step paths do not establish personal culpability, coordinated action or causation. Exported paths contain dated records and source links. Source counts refer to records and do not certify independent reporting.
