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
People additionally need `"type": "person"`, `"role_kind": "office_holder" | "candidate" | "public_figure"` and `"public_role": "Minister of Interior"`.

Check before opening a pull request: `python scripts/validate_entities.py`.
