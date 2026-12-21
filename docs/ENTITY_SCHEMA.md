# Profile schema (`config/entities.json`)

Allowed fields only; anything else fails validation.

```json
{
  "id": "example-defence-league",
  "name": "Example Defence League",
  "type": "group",                       // group | party | agency | person
  "iso3": "HUN",
  "aliases": ["EDL"],                    // used to match headlines (multi-word, or acronyms of 3+ capitals)
  "ideology": ["far-right"],             // descriptive tags only: far-right, far-left, populism, fascism, nazism,
                                         // christian-nationalism, techno-authoritarianism, ethnonationalist, ... other
  "summary": "One factual sentence (max 500 characters).",
  "claims": [{"date": "2026-03-01", "text": "Held an armed march outside parliament.",
              "category": "violence",    // violence | press | courts | elections | minorities | context
              "source": "https://example.org/report"}],
  "sources": ["https://example.org/report"],
  "reviewed_by": "your-name", "reviewed_on": "2026-11-01",
  "status": "active",                    // active | disputed | retired
  "response": {"text": "The group's published response.", "source": "https://example.org/response"}
}
```
Organisation profiles (not people) may also list documented connections for the network map, each with its own source:

```json
  "links": [{"to": "RUS",                     // a country code, a Wikidata item (Q123) or another profile id
             "type": "funded_by",             // funded_by | affiliated_with | allied_with | owned_by | split_from
             "since": "2019", "until": "2023-06",   // optional: YYYY, YYYY-MM or YYYY-MM-DD
             "source": "https://example.org/annual-report-2019",   // required: the record that shows it
             "note": "Grant disclosed in the 2019 annual report."}]   // optional, max 300 characters
```

People additionally need `"type": "person"`, `"role_kind": "office_holder" | "candidate" | "public_figure"` and `"public_role": "Minister of Interior"`.

Check before opening a pull request: `python scripts/validate_entities.py`.
