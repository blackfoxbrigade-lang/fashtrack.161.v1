# Regression scenarios (master directive, section 18)

Each scenario, its status and the test that covers it. A skipped or simulated test is reported as such; a scenario is
"Covered" only when an automated test exercises it. Status counts: Covered 50, Covered by design 1, Known limitation 1, Not applicable yet 1, Not covered 6, Partial 6.

| # | Scenario | Status | Test or reason |
|---|---|---|---|
| 1 | One article reproduced 100 times | Covered | `test_source_balanced_counts_copies_once`, `test_copy_detection_ignores_publisher_suffix`, `test_status_describes_reporting` (copies are syndication, never corroboration) |
| 2 | Fifty additional feeds for one country | Covered (simulation) | `scripts/compare_models.py` feed-expansion scenarios (COVERAGE_BIAS.md); diminishing returns `test_diminishing_returns` |
| 3 | Independent reporting disappears | Covered | `test_regional_blackout_is_a_visible_coverage_problem`; scores never lowered for silence (`test_pooled_model_is_flagged_for_silent_countries`) |
| 4 | Internet shutdown | Covered | `test_shutdown_headlines_are_press_events`, `test_silence_after_the_shutdown_is_a_coverage_problem_not_calm` |
| 5 | Unrelated bilingual reports | Covered | `test_gate_and_scoring_exclusion` (topic alone never corroborates) |
| 6 | One article matching several unrelated events | Covered | `test_gate_and_scoring_exclusion` (one-to-one matching) |
| 7 | Language eligibility crossing | Covered | `test_eligibility_state_machine` |
| 8 | Repeated eligibility fluctuations | Covered | `test_eligibility_state_machine` (hysteresis), `scripts/sim_language_gate.py` |
| 9 | Incomplete accidental-control windows | Covered | `test_gate_and_scoring_exclusion`, `test_incomplete_control_holds_language_state` |
| 10 | Existing law repealed | Partial | Legislation stages and recovery tags (`test_recovery_is_split_from_announcements`); repeal as a stage not yet modelled |
| 11 | Proposed legislation defeated | Covered | `test_stage_mapping`, `test_bills_api_adapter` |
| 12 | Court reverses a government decision | Covered | `test_followups_need_names_and_a_development`; lifecycle `possibly_reversed`, never resolved automatically (`LifecycleTest`) |
| 13 | Government leadership changes | Covered | Office-holders come from Wikidata daily (`pipeline/leaders.py`); `test_leadership_change_moves_attribution`, `test_daily_refresh_keeps_last_good_list` |
| 14 | Organisational name changes | Not covered | Profiles carry aliases; no automatic rename handling |
| 15 | Foreign country mentioned incidentally | Covered | `AttributionTest` (nationality yields to the acting government); nationality rules in `pipeline/countries.py` |
| 16 | Missing historical observations | Covered | `test_gaps_are_missing_not_flat`, `test_unsorted_and_missing_dates` |
| 17 | Missing expert baseline | Covered | `test_minimum_evidence_without_baseline` |
| 18 | AI model unavailable | Covered | Rules-only fallback; health note; `test_unjudged_candidates_are_dropped_when_time_runs_out`, `test_optional_parts_never_decide` |
| 19 | Inconsistent model results | Not covered | Cross-model agreement is measured offline (EVALUATION.md); no runtime check |
| 20 | Satellite imagery unavailable | Covered | `resilience.js`: failed imagery download |
| 21 | WebGL unavailable | Covered | `resilience.js`: WebGL unavailable (2D map, keyboard, no errors) |
| 22 | Context loss during use | Covered | `resilience.js`: lost WebGL context |
| 23 | News retraction | Covered (via corrections log) | `LifecycleTest`: corrections-log entry gives `retracted`; retractions are not detected automatically (L19) |
| 24 | Administrative boundary changes | Partial | Kenya and DR Congo replaced (`test_match_counties_by_name_then_by_point`); `geography_version` in every release; other boundaries outdated (L8) |
| 25 | Source ownership changes | Not covered | Needs documented ownership data (matrix 4.2) |
| 26 | Multiple independent severe events | Covered | `test_scoring_bounds_and_monotonic`, `test_diminishing_returns` |
| 27 | State-controlled reporting | Not covered | Sources are not yet flagged as state-controlled |
| 28 | Ordinary democratic elections | Partial | Election rules need an abuse action (`test_classify`); no dedicated fixture |
| 29 | Unrelated international conflict | Partial | Combat filter in `rule_type` (junta-in-combat rule, 1.15.1); covered by `test_classify` cases, no dedicated fixture |
| 30 | Separate protests involving the same institution | Covered | `test_separate_incidents_with_the_same_institution_stay_separate` |
| 31 | Partial dataset publication | Covered | `resilience.js` mixed generation; `test_mixed_generations_rejected_at_build_and_verify` |
| 32 | Empty release manifest | Covered | `test_empty_null_and_non_objects_rejected` |
| 33 | Invalid release manifest | Covered | `test_schema_timestamp_and_identifiers`, `test_sizes_checksums_and_validation_state`, `test_duplicate_dataset_keys_rejected` |
| 34 | Missing required datasets | Covered | `test_missing_and_unknown_datasets`, `test_missing_required_file_on_disk` |
| 35 | Mismatched dataset generations | Covered | `test_mixed_generations_rejected_at_build_and_verify`, `resilience.js` |
| 36 | Offline access to previous verified releases | Covered | `resilience.js`: offline restart |
| 37 | Major configuration changes | Covered | `test_fingerprint_changes_with_parameters_and_baseline` |
| 38 | Historical methodology changes | Covered | `test_methodology_change_is_not_a_political_change`, `test_no_comparison_across_methodology_change` |
| 39 | Missing optional information | Covered | `resilience.js`: optional files missing; `test_optional_parts_never_decide` |
| 40 | Incorrect language detection | Covered | Headlines checked against each feed's configured language (`pipeline/langcheck.py`); `test_feed_in_another_language_is_reported` |
| 41 | Ambiguous geography | Covered | Geography fixtures (`test_cases`, `scripts/geo_eval.py --gate`) |
| 42 | Syndication mistaken for corroboration | Covered | `test_status_describes_reporting`, `test_source_balanced_counts_copies_once` |
| 43 | Recovery announcement without implementation | Covered | `test_recovery_is_split_from_announcements` |
| 44 | Subsequently reversed recovery | Not covered | Recovery stages beyond announced/implemented not yet modelled (matrix 6.5) |
| 45 | Municipal financial difficulty without political abuse | Not applicable yet | Municipal fiscal module not built (matrix 7.3) |
| 46 | Controversial but democratically enacted legislation | Covered by design | The legislation monitor is never scored (`test_categories_are_subjects_not_false_matches`; LEGISLATION section in METHODOLOGY.md) |
| 47 | Publication date differing from event date | Not covered | Events are dated by publication |
| 48 | Conflicting unresolved evidence | Covered | `LifecycleTest`: `disputed`, never resolved automatically |
| 49 | Multiple reports of one continuing development | Covered | `test_continuing_development_in_different_words_is_one_event`, `test_consolidate_merges_stored_reports_and_keeps_their_ids` |
| 50 | Different incidents with identical headlines | Known limitation | Merged within 3 days (L9) |
| 51 | Extremely limited reporting coverage | Covered | `test_summary_flags_single_outlet_and_never_scores_risk`; reporting coverage labels |
| 52 | Personal-style registrant imported as a firm | Covered | `test_registrants_need_positive_organisational_evidence`, `test_publish_drops_person_shaped_firms_from_older_state` |
| 53 | Ambiguous corporate entity | Covered | `test_registrants_need_positive_organisational_evidence` (person-named LLCs held) |
| 54 | Interrupted registration periods | Covered | `test_relationship_periods_keep_gaps_and_merge_only_overlaps`, e2e as-of year |
| 55 | Multiple principals with different dates | Covered | `test_interrupted_registration_with_two_principals_and_held_individual` |
| 56 | Invalid network relationship endpoints | Covered | `publish` keeps only edges whose ends exist (`test_weekly_refresh_failure_keeps_previous_and_publish_adds_governments`) |
| 57 | Unknown relationship termination dates | Covered | An open FARA registration is current by FARA's own record; unknown starts stay unknown (`test_relationship_periods_…`) |
| 58 | Network historical playback | Covered | e2e: as-of year and interrupted relationship |
| 59 | Unrelated service-worker cache preservation | Covered | `resilience.js`: never deletes another app's cache |
| 60 | Failed deployment after successful CI | Covered | `test_failed_deployment_blocks_the_release` |
| 61 | Incorrect version metadata | Covered | `test_ci_health_notes_versions`; `scripts/check_docs.py` (version = changelog) |
| 62 | Documented source licensing restrictions | Partial | ACLED counts only, never listed (DATA_LICENSING.md); no automated test of the exclusion yet |
| 63 | Mixed reporting and scoring confidence | Partial | Evidence dimensions published per country; no dedicated fixture |
| 64 | Read-only research export integrity | Covered | `test_zip_has_manifest_datasets_archives_and_checksummed_readme` |
| 65 | Historical archive restoration | Covered | `backup.yml` daily restoration drill; `test_snapshot_round_trip_and_previous_day` |
