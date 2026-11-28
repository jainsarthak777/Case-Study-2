# Case 2 — Wagesheet vs ECR compliance verification
Independent local web application. Python 3.10–3.12 recommended. No paid service or model key. Intended for local, trusted single-user evaluation; do not expose to the public internet.

## Run (Windows / IDE)
Open this folder (`case-2`) in VS Code or PyCharm, use its terminal:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:8002. On macOS/Linux use `source .venv/bin/activate` instead. If PowerShell blocks activation, use `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe app.py`. Setup is designed for under 15 minutes with normal package downloads; cold setup was not timed.

Upload the three files in `sample_data/`, submit, and open the job results. You can close the browser and reopen the saved job later. Download the Excel report. Stop the application with Ctrl+C. Run `python -m pytest -q` for regression tests.

## Original Prozo data and provenance
Original folder: https://drive.google.com/drive/folders/1fcjJxFvJvY6Wnhm-E93Xs51fDqHZsjW3
The three bundled files are reconstructed from the accessible extracted sample rows, not byte-for-byte originals. The wage and contribution amounts, IDs and names needed for reconciliation match the source. Nonessential PDF metadata, page layout and some days/wages fields are simplified. Download the actual originals from Drive for the final evaluation, particularly to validate original PDF layout. `sample_outputs/` was produced by the engine from these reconstructed files. No sample IDs, employee names, expected counts or amounts are used by the engine. Expected PF: 9 matched, 1 name mismatch, 1 amount mismatch, 1 missing. ESIC: 8 matched, 1 name mismatch, 1 amount mismatch, 2 missing. Amount differences: -300 PF, -20 ESIC (ECR minus wage).

## Approach
- `app.py`: FastAPI server, SQLite persistent jobs, background worker, upload validation, status polling and report downloads. Single worker; queued/running jobs replay on restart. Local runtime files are excluded from Git.
- `engine.py`: Finds actual wagesheet headers, preserves identifier strings, parses PDF tables by headers first then anchored row regex, and records source page/raw text. Uses exact UAN (12 digits) and IP Number (10 digits). PF compares EE share, ESIC compares IP contribution. Decimal amount comparison is exact by default. Duplicate identifiers, ambiguous names or incomplete extraction are review cases rather than false matches. Reports include independent verdicts, differences, summary, exceptions and evidence.
- `matching_rules.json`: Fuzzy policy: Unicode normalization, case/punctuation cleanup, sorted tokens for reordered names, conservative single-token typo acceptance. Default auto-score >=95 and token score >=85; >=85 overall without safe acceptance is review; lower is name mismatch. Very short names and unequal token counts are not automatically fuzzy accepted. Exact normalized/token-order equality accepted. Thresholds are starting points, not validated accuracy claims. An extra Review required status avoids treating ambiguous names as compliant. Do not fuzzy-match identifiers.
- `calibrate.py`: Optional supervised threshold calibration, not a mandatory neural network. Prepare labeled name pairs with `wagesheet_name,ecr_name,match` (0/1), then run `python calibrate.py sample_data/name_pairs.csv` for candidate rules. Use a representative training set and separately held-out validation pairs before `--apply`. Calibration minimizes false accepts first, then missed true matches; the included tiny pair set is illustrative, not representative. Only name thresholds change.

## Limitations and improvement
Searchable PDFs are supported. Scanned PDFs require OCR conversion before upload (not built in). Multi-page iteration and simple wrapped-row fallback implemented, but arbitrary multi-column formats and split headers may need new parsing adapters. Distinct PF repository/ECR names without extractable table geometry are sent to review. Original PDFs have not been run byte-for-byte in this environment. Missing verdicts become review if known parsing errors exist. A page silently omitted by an unfamiliar layout remains a risk. This is reconciliation against submitted filings, not independent proof of money reaching authorities. No wage-month/agency cross-check implemented; add validation of establishment and filing metadata before production. Improve with OCR fallback, page coverage validation, multi-layout fixtures, access controls and encryption/retention policy. Never commit real employee data to public Git.

## Demo walkthrough (under 5 min)
Start server, upload fixtures, show progress and saved job, open summary, highlight two amount mismatches and missing/name exceptions, download report, explain threshold calibration and use a new unseen file. Record locally for submission; no video or deployment included.
