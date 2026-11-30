# B42 independent historical-text gallery evaluation — 2026-11-30

Verdict: **PASS_REAL_DATA_CHECKS for the corrected v2 source-text gallery.**
This is not an NLP/embedding experiment, model acceptance, clinical identity
verification, or approval to use final-holdout outcomes. No screenshot/UI-layout
review was performed by this evaluator; the coordinator owns that check.

## Versions inspected

- Module `text_examples_b42.py` SHA-256:
  `9bbb97be572093b0673f8da743652ce633784aec2473e7620a7df43d9d16a91a`.
- Focused tests SHA-256:
  `b115e91c784b72bd3febcd8da4a495eb82a03551d0d7f5c7d50397dee464ebe2`.
- HTML template SHA-256:
  `96523a42e03af61c94cc03d3a699db0a6d1189a02a2a2ebe5aeff38ebd32d595`.
- Accepted gallery manifest: `data/processed/b42_text_examples_2026-11-30_v2/manifest.json`,
  SHA-256 `7fc5bef295cf7e8f7915556f1f81e122a7732071d44a097fae0f9e32dfcad29d`.
- Corrected viewer: [trial-text-examples-v2.html](../visualizations/trial-text-examples-v2.html).
  The original v1 JSON and viewer were not edited by this evaluator.

## Executed checks and measured evidence

From repository root, project Python with ordinary escalation because its
framework library is sandbox-blocked:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -m pytest -q -p no:cacheprovider phase-by-phase/tests/test_text_examples_b42.py
```

- Initial check: exit 0, **5 passed in 2.06 seconds**.
- Repeated after the version-label/history-link correction: exit 0,
  **5 passed in 1.63 seconds**.

Independent read-only Python/DuckDB replay scripts executed with
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=phase-by-phase/src .venv/bin/python -`:

1. Authenticated **all 144 input hashes** in the gallery manifest: zero
   mismatches. This includes authenticated core/child partitions, inherited
   target features, and the relevant cleaned arms/interventions. The v2 input
   hash map is identical to v1's authenticated map.
2. Reproduced selection from only NCT/version/date/phase/sponsor projections:
   **six identical NCTs**, two each from pure Phase 1/2/3, first public 2016–18.
   No target outcome or status value was used in selection.
3. Independently joined raw core on exact `(nct_id,nct_version)` and compared
   all seven exported text fields against gallery JSON: **exact equality**,
   including nulls and complete strings. Summary lengths range 209–2,262
   characters, detailed descriptions 902–6,029, and eligibility 94–5,420.
4. Independently replayed every child record from authenticated raw partitions
   at the selected exact historical keys. All projected values, source-file
   pointers and obsolete flags match the JSON exactly:

   | Child table | Rows | Exact raw equality | Obsolete rows |
   | --- | ---: | --- | ---: |
   | Protocol arms | 12 | Yes | 0 |
   | Interventions | 12 | Yes | 0 |
   | Arm/intervention links | 32 | Yes | 0 |
   | Planned primary outcomes | 11 | Yes | 0 |
   | Conditions | 11 | Yes | 0 |

5. Checked all 32 raw link rows against their own trial/version's arm and
   intervention ordinal sets: **32 resolved, zero dangling references**.
   Raw rows remain preserved; the viewer deduplicates displayed intervention
   ordinals rather than asserting that bidirectional source rows are distinct
   drugs or verified cross-trial identities.
6. Verified both v1 output hashes and both v2 output hashes. The v2 module and
   template hashes match its manifest. Its only per-trial payload change from
   v1 is the six history URLs; all actual source wording is unchanged.

All replay scripts completed with exit 0 except an initial v2 hash-check helper
that interpreted the viewer path as relative to the data directory. The
manifest's viewer path is relative to repository-root invocation, while
`examples.json` is relative to its data directory. Resolving those actual path
conventions completed the check successfully; this was an audit-helper error,
not missing output.

## Historical/public-date and leakage checks

| NCT | Phase | Exact internal version | First-public date |
| --- | --- | ---: | --- |
| NCT03054610 | 1 | 0 | 2017-02-15 |
| NCT03684694 | 1 | 0 | 2018-09-26 |
| NCT02966873 | 2 | 0 | 2016-11-17 |
| NCT03051360 | 2 | 0 | 2017-02-13 |
| NCT02864888 | 3 | 0 | 2016-08-12 |
| NCT03789591 | 3 | 0 | 2018-12-28 |

For all six, the inherited `target_archive_left_truncated` flag is false;
the target checkpoint, inherited registry study-first-post date, raw core
study-first-post date and raw core last-update-post date agree. No later
historical version was joined. Child timing is inherited from its exact
historical parent; it is not independently verified child-publication timing.

Source inspection confirms only the explicit design-text fields, protocol
arms/interventions/links, planned primary outcomes and conditions are projected.
No completion/status/stopping-reason/result-analysis field is exported. A
recursive exported-key check found **zero forbidden payload keys**. No
2024+ target/outcome partition, result child, model, embedding or NLP training
was opened or executed in this evaluation. Authentication hashes files but
does not project their outcome values.

## Correction and scope limits

V1 called stored `ct_gov_version=0` a verified ClinicalTrials.gov display version
and constructed `a=0` historical links. That interpretation was unsupported.
V2 correctly labels it **stored ct_gov_version field**, says website numbering
is not verified, and links to record history without an asserted version
selector. All six corrected links and the rendered template wording pass the
read-only check. V1 is preserved but is not the approved viewer.

The viewer explicitly states: “No embeddings, NLP-derived regimens or new model
scores have been produced.” It distinguishes planned wording from efficacy,
registry links from clinical identity, and prospective text modeling from work
already run. Exported full strings are preserved; shortened overview/eligibility
excerpts are marked and full eligibility remains available.

No remaining data/provenance blocker was observed for this six-example gallery.
These illustrative examples do not certify all historical text as leakage-free
or authorize a later text-model experiment. B40/B41/B35 source and model gates
are unchanged.
