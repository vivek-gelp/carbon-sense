Built files the page reads. On `main` this is one frozen month (November 2026) so the page and its smoke test work from a clean checkout.
The daily `refresh` workflow rebuilds the rolling 30 days and publishes the live copy, with `data/served/latest` for the API, on the `served-data` branch, which is what gets hosted. Results are never edited by hand.
