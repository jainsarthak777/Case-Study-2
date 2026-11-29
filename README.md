# Wagesheet vs. ECR Compliance Verification

**Prozo | Entrepreneur in Residence (Agentic AI) — Case Study 2**

An automated document reconciliation system that verifies employee-level PF and ESIC contributions by comparing vendor wagesheets against statutory ECR filings.

**Python · FastAPI · SQLite · OpenPyXL · pdfplumber · RapidFuzz**

---

## 1. Project Overview

Vendor agencies deploy contract employees across fulfilment centres and submit monthly wagesheets along with statutory PF and ESIC Electronic Challan cum Return (ECR) documents.

Manually verifying hundreds of employee records across these documents is time-consuming and susceptible to human error.

This application automates the reconciliation process by extracting employee information, matching statutory identifiers, validating employee names, and comparing contribution amounts.

It generates employee-level verification results, highlights discrepancies, and provides a downloadable Excel report containing summary counts, exceptions, and source evidence.

### Key Objectives

- Automate employee-level PF and ESIC reconciliation.
- Verify employees using UAN and IP Number.
- Detect name and contribution mismatches.
- Identify missing and ambiguous employee records.
- Maintain traceability through source evidence.
- Generate downloadable compliance reports.

## 2. Key Features

- **Three-document upload:** Upload wagesheet Excel, PF ECR PDF, and ESIC ECR PDF.
- **Automated extraction:** Extract employee records from Excel and searchable PDF documents.
- **Identifier-based matching:** Match PF records using UAN and ESIC records using IP Number.
- **Name verification:** Normalize names and handle reordered names and minor spelling variations.
- **Contribution verification:** Compare wagesheet PF and ESIC deductions against the respective ECR contributions.
- **Discrepancy detection:** Identify matched, name mismatch, amount mismatch, missing, and review-required records.
- **Background processing:** Process submitted jobs without keeping the browser request occupied.
- **Persistent jobs:** Save job metadata and allow users to revisit previously submitted jobs.
- **Excel reporting:** Generate downloadable reports with summary, employee verification, exceptions, source evidence, and validation information.

## 3. Run Locally (Windows / IDE)

The application is designed to run locally without paid API keys, external AI services, or a separate database server.

**Prerequisites**

- Python 3.10–3.12 recommended.
- Git (if cloning the repository).
- Internet access for initial dependency installation.

### Step 1: Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd case-2
```

Alternatively, open the downloaded `case-2` folder directly in VS Code or PyCharm.

### Step 2: Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 3: Activate the Environment

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 5: Start the Application

```bash
python app.py
```

Open the following address in your browser:

```text
http://127.0.0.1:8002
```

### Step 6: Upload Documents

Upload all three required documents:

1. Vendor wagesheet (`.xlsx`).
2. PF ECR (`.pdf`).
3. ESIC ECR (`.pdf`).

Submit the job and wait for document processing to complete.

### Step 7: View and Download Results

- Open the submitted job.
- View the processing status.
- Review employee-level PF and ESIC verification results.
- Inspect discrepancies and source evidence.
- Download the generated Excel report.

You can close the browser and reopen the saved job later, provided the application and its local runtime data remain available.

### Alternative Windows Execution

If PowerShell blocks virtual environment activation:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

### Stop the Application

Press `Ctrl + C` in the terminal.

### Run Automated Tests

```bash
python -m pytest -q
```

**Setup time:** The installation process is designed to take under 15 minutes with normal package downloads. A cold installation has not been independently timed.

---

## 4. Original Prozo Data and Provenance

**Original sample data:**

[Prozo Case Study 2 – Sample Data](https://drive.google.com/drive/folders/1fcjJxFvJvY6Wnhm-E93Xs51fDqHZsjW3)

The bundled files inside `sample_data/` are reconstructed from the accessible extracted sample rows. They are not byte-for-byte copies of the original PDFs.

The employee names, identifiers, and contribution amounts required for reconciliation are preserved. Some nonessential PDF metadata, page layout, and other fields have been simplified.

The original PDFs should be downloaded and tested before final evaluation, particularly to validate compatibility with their actual PDF layouts.

The files inside `sample_outputs/` were generated by running the reconciliation engine against the bundled reconstructed inputs.

No sample employee names, identifiers, expected counts, or amounts are hard-coded into the reconciliation engine.

### Expected Sample Results

| Verification Status | PF | ESIC |
|---|---:|---:|
| Matched | 9 | 8 |
| Name Mismatch | 1 | 1 |
| Amount Mismatch | 1 | 1 |
| Missing | 1 | 2 |
| **Total** | **12** | **12** |

Sample amount differences:

- PF: ₹300 difference.
- ESIC: ₹20 difference.

Differences are calculated as ECR contribution minus wagesheet contribution.

---

## 5. System Architecture

The application follows a modular processing architecture.

### Workflow

```mermaid
flowchart TD
    A[Document Upload] --> B[FastAPI Application]
    B --> C[Background Job Processing]
    C --> D[Document Extraction]

    D --> E[Wagesheet Excel Parser]
    D --> F[PF ECR PDF Parser]
    D --> G[ESIC ECR PDF Parser]

    E --> H[Data Normalization]
    F --> H
    G --> H

    H --> I[Employee Matching Engine]

    I --> J[PF Verification]
    I --> K[ESIC Verification]

    J --> L[Status Classification]
    K --> L

    L --> M[Summary and Exceptions]
    L --> N[Source Evidence]

    M --> O[Excel Report Generation]
    N --> O

    O --> P[Downloadable Results]
```

### Main Components

| Component | Responsibility |
|---|---|
| `app.py` | FastAPI server, uploads, background jobs, status polling, SQLite persistence, and report downloads |
| `engine.py` | Document extraction, normalization, matching, reconciliation, and report generation |
| `matching_rules.json` | Configurable name-matching and amount-tolerance rules |
| `calibrate.py` | Optional supervised calibration of name-matching thresholds |
| `templates/` | Frontend templates |
| `runtime/` | Local job database, uploaded documents, and generated reports |
| `tests/` | Automated tests |

---

## 6. Technology Stack and Design Decisions

| Technology | Purpose |
|---|---|
| Python | Core application and reconciliation logic |
| FastAPI | Backend web framework |
| HTML, CSS, JavaScript | Frontend interface |
| Jinja2 | HTML templating |
| OpenPyXL | Excel extraction and report generation |
| pdfplumber | PDF text and table extraction |
| RapidFuzz | Fuzzy employee-name comparison |
| SQLite | Persistent job metadata |
| ThreadPoolExecutor | Background job processing |
| Pytest | Automated testing |

### Why This Approach?

The problem primarily involves structured document extraction, employee identification, and financial reconciliation.

A lightweight Python-based architecture was selected to keep the application easy to run, maintain, and evaluate.

- FastAPI provides a lightweight backend for document uploads and job management.
- pdfplumber extracts text and tables from searchable PDF documents.
- OpenPyXL handles wagesheet processing and Excel report generation.
- RapidFuzz supports controlled name matching.
- SQLite provides local persistence without requiring a separate database server.
- ThreadPoolExecutor allows document processing to happen outside the upload request.

The current implementation uses deterministic rules and fuzzy string matching instead of an external LLM or paid AI API.

This is intentional: financial reconciliation requires explainable, repeatable decisions. A probabilistic LLM-based decision for contribution matching could introduce unnecessary uncertainty.

---

## 7. Employee Matching and Verification Logic

The reconciliation engine performs PF and ESIC verification independently for every employee.

### 7.1 Identifier Matching

The system uses two primary identifiers:

- PF: UAN (12 digits).
- ESIC: IP Number (10 digits).

Identifiers are normalized and validated before matching.

**Identifier matching is exact.** Fuzzy matching is not applied to UAN or IP Numbers.

This prevents employees with similar identifiers from being incorrectly matched.

### 7.2 Name Normalization

Before comparing employee names, the system performs:

1. Unicode NFKC normalization.
2. Case normalization.
3. Punctuation and separator cleanup.
4. Whitespace normalization.
5. Token-based comparison to support reordered names.

For example:

| Wagesheet | ECR | Expected Behaviour |
|---|---|---|
| Amit Kumar | KUMAR AMIT | Reordered name accepted |
| Dinesh Prasad | Devendra Prasad | Not automatically accepted |
| Rekha Sharma | Renu Sharma | Not automatically accepted |

### 7.3 Fuzzy Matching Policy

The application uses RapidFuzz with configurable thresholds.

Current defaults in `matching_rules.json`:

| Parameter | Value |
|---|---:|
| Automatic match score | 95 |
| Minimum token score | 85 |
| Review score | 85 |
| Amount tolerance | 0 |

The matching policy:

- Exact normalized and token-order matches are accepted.
- Reordered names are supported through sorted-token comparison.
- Minor spelling variations can be accepted when overall and individual token thresholds are satisfied.
- Ambiguous names are sent for manual review.
- Names that do not satisfy the matching criteria are not automatically accepted.
- Very short names and unequal token counts are not automatically fuzzy accepted.

The configured thresholds are starting points, not claims of statistically validated matching accuracy.

### 7.4 Contribution Verification

**PF Verification**

```text
PF Difference = ECR EE Share - Wagesheet PF
```

**ESIC Verification**

```text
ESIC Difference = ECR IP Contribution - Wagesheet ESIC
```

The default amount tolerance is zero.

The application uses decimal arithmetic for monetary comparisons to avoid floating-point comparison errors.

---

## 8. Verification Status and Business Rules

Each employee receives separate PF and ESIC verification verdicts.

| Status | Description |
|---|---|
| Matched | Identifier, name, and contribution amount match |
| Name Mismatch | Identifier exists, but the employee name does not satisfy matching rules |
| Amount Mismatch | Identifier and name match, but the contribution amount differs |
| Missing | Employee identifier does not appear in the corresponding ECR |
| Review Required | Duplicate identifiers, ambiguous names, invalid records, or incomplete extraction require manual verification |

### Verification Order

1. Validate the employee identifier, name, and contribution amount.
2. Check for duplicate identifiers.
3. Find the corresponding identifier in the ECR.
4. Check for ambiguous records.
5. Compare employee names.
6. Compare contribution amounts.
7. Assign the final status and reason.

If extraction errors prevent a reliable determination, the application avoids automatically declaring an employee Missing.

This conservative approach helps prevent false compliance conclusions.

---

## 9. Matching Rules Calibration

The project includes `calibrate.py` for optional supervised calibration of name-matching thresholds.

Calibration is not a mandatory neural network or machine-learning model.

### Input Format

Prepare a CSV containing labeled name pairs:

```csv
wagesheet_name,ecr_name,match
Amit Kumar,Kumar Amit,1
Rahul Sharma,Rahul Verma,0
```

Here:

- `1` represents a genuine name match.
- `0` represents a non-match.

### Run Calibration

```bash
python calibrate.py sample_data/name_pairs.csv
```

The script generates candidate matching rules.

Use a representative labeled dataset and a separate held-out validation dataset before applying new thresholds.

To apply calibrated rules:

```bash
python calibrate.py sample_data/name_pairs.csv --apply
```

Calibration prioritizes minimizing false accepts before reducing missed true matches.

The included sample name-pair dataset is illustrative and is not large or representative enough to establish real-world accuracy.

Only name-matching thresholds are changed through calibration.

---

## 10. Sample Results and Generated Reports

The application generates an Excel workbook containing five worksheets.

| Worksheet | Description |
|---|---|
| Summary | PF and ESIC verification counts |
| Employee verification | Employee-level PF and ESIC results |
| Exceptions | Records requiring attention |
| Source evidence | Extracted ECR records and source-page information |
| Validation | Parsing issues and unlinked ECR identifiers |

The workbook includes formatted headers, filters, and frozen header rows to make the results easier to review.

### Sample Output Files

Located in `sample_outputs/`:

- `report.xlsx` – Generated reconciliation workbook.
- `result.json` – Structured reconciliation results.

### Example: PF Amount Mismatch

| Field | Value |
|---|---:|
| Employee | Vikram Thakur |
| Wagesheet PF | ₹1,654 |
| ECR EE Share | ₹1,354 |
| Difference | -₹300 |
| Status | Amount Mismatch |

### Example: ESIC Amount Mismatch

| Field | Value |
|---|---:|
| Employee | Neha Mishra |
| Wagesheet ESIC | ₹86 |
| ECR IP Contribution | ₹66 |
| Difference | -₹20 |
| Status | Amount Mismatch |

---

## 11. Application Screenshots

The following screenshots will demonstrate the actual application workflow.

### Application Home Page

![Application Home Page](docs/screenshots/home.png)

### Document Upload

![Document Upload](docs/screenshots/upload.png)

### Background Processing

![Processing Progress](docs/screenshots/progress.png)

### Employee Verification Results

![Verification Results](docs/screenshots/results.png)

### Summary Dashboard

![Summary Dashboard](docs/screenshots/summary.png)

### Downloadable Excel Report

![Excel Report](docs/screenshots/report.png)

*Replace these placeholders with actual screenshots before publishing the repository.*

---

## 12. Project Structure

```text
case-2/
│
├── app.py
├── engine.py
├── calibrate.py
├── matching_rules.json
├── requirements.txt
├── README.md
├── .gitignore
│
├── templates/
│   └── index.html
│
├── sample_data/
│   ├── Sample_Wagesheet_Aug25.xlsx
│   ├── PF_ECR_AUG25_reconstructed.pdf
│   ├── ESIC_ECR_AUG25_reconstructed.pdf
│   └── name_pairs.csv
│
├── sample_outputs/
│   ├── report.xlsx
│   └── result.json
│
├── tests/
│   ├── test_engine.py
│   └── test_web.py
│
├── docs/
│   └── screenshots/
│
└── runtime/
    ├── jobs.sqlite
    └── [generated job files]
```

Runtime files, virtual environments, Python caches, and temporary files are excluded from Git.

---

## 13. Error Handling and Edge Cases

| Scenario | Expected Handling |
|---|---|
| Unsupported file extension | Upload rejected |
| Empty uploaded file | Upload rejected |
| File exceeding 50 MB | Upload rejected |
| Missing wagesheet headers | Processing error |
| Empty wagesheet | Processing error |
| Invalid identifiers | Review Required |
| Duplicate identifiers | Review Required |
| Missing employee in ECR | Missing, unless extraction errors prevent confirmation |
| Ambiguous PF name columns | Review Required |
| Invalid contribution values | Review Required |
| Corrupt PDF | Processing failure |
| Scanned PDF without extractable text | Extraction issue recorded for review |

The system records source-page information and raw extracted evidence where available to support manual verification.

---

## 14. Testing

The application includes automated tests using Pytest.

### Run Tests

```bash
python -m pytest -q
```

The bundled test suite currently contains five passing tests.

Test scenarios cover the reconciliation engine, name matching, sample processing, and web application workflows.

The tests validate the bundled reconstructed sample dataset and selected edge cases. They do not establish accuracy across every possible real-world ECR format.

---

## 15. Known Limitations

The current implementation focuses on searchable PDFs and the document structures available in the provided sample dataset.

1. **Scanned PDFs:** Built-in OCR is not implemented. Scanned documents require OCR conversion before upload.

2. **PDF Layout Variations:** Unfamiliar multi-column layouts, split headers, and different ECR formats may require additional parsing adapters.

3. **PF Name Columns:** PF records with ambiguous name columns or insufficient extractable table geometry are sent for manual review.

4. **Extraction Completeness:** An unfamiliar PDF layout could cause a page or record to be omitted without a definitive extraction error. This remains a known risk.

5. **Original PDF Validation:** The original PDFs have not been tested byte-for-byte in this environment. The bundled reconstructed PDFs have been used for demonstration.

6. **Background Processing:** The application uses a single background worker, so multiple jobs are processed sequentially.

7. **Local Storage:** SQLite stores job metadata, while uploaded documents and generated reports are stored in local runtime directories.

8. **Production Security:** The application is intended for trusted local single-user evaluation. Authentication, role-based access, encryption, and formal data-retention controls are not implemented.

9. **Compliance Scope:** The application reconciles submitted wagesheets against submitted ECR filings. It does not independently prove that funds have reached the authorities' bank accounts.

10. **Additional Business Validation:** Wage-month and agency-level cross-checks are not currently implemented.

---

## 16. What I Would Improve With More Time

With additional development time, I would focus on the following improvements:

### Document Processing
- Add OCR fallback for scanned PDFs.
- Support additional PF and ESIC ECR layouts.
- Improve handling of multi-column tables and wrapped rows.
- Add page-level extraction completeness validation.
- Introduce more comprehensive document validation.

### Matching and Verification
- Expand the labeled name-matching dataset.
- Calibrate thresholds using representative training and validation data.
- Improve duplicate and ambiguous-record resolution.
- Introduce human-reviewed matching corrections.
- Maintain a detailed audit trail of matching decisions.

### Application and Scalability
- Add authentication and role-based access.
- Support concurrent background processing.
- Introduce secure document storage.
- Implement configurable file-retention policies.
- Maintain historical reconciliation records.
- Improve monitoring and job recovery.

### Reporting
- Add discrepancy analytics.
- Introduce filing-period and agency-level validation.
- Provide historical compliance comparisons.
- Improve exception prioritization.

---

## 17. Prozo Assignment Requirements Checklist

The following table maps the implementation and documentation to the Case Study 2 requirements.

| Prozo Requirement | Implementation |
|---|---|
| Upload vendor wagesheet | Implemented |
| Upload PF ECR PDF | Implemented |
| Upload ESIC ECR PDF | Implemented |
| Employee-level PF verification | Implemented |
| Employee-level ESIC verification | Implemented |
| UAN and IP Number matching | Implemented |
| Name mismatch detection | Implemented |
| Amount mismatch detection | Implemented |
| Missing employee detection | Implemented |
| Name variation tolerance | Conservative fuzzy matching |
| Separate PF and ESIC statuses | Implemented |
| Downloadable spreadsheet | Implemented |
| Summary counts | Implemented |
| Background processing | Implemented |
| Persistent job metadata | SQLite |
| Larger unseen dataset validation | Requires further testing |

### Assignment Deliverables

- [x] Source code and local application.
- [x] README with local setup instructions.
- [x] Technical approach and design rationale.
- [x] Known limitations and future improvements.
- [x] Bundled test data.
- [x] Generated sample outputs.
- [ ] Actual application screenshots.
- [ ] Demo video (up to five minutes) or deployed URL.
- [ ] Final validation against original Prozo PDFs.

---

## 18. Demo Walkthrough (Under 5 Minutes)

A suggested demonstration sequence:

| Time | Demonstration |
|---|---|
| 0:00–0:30 | Introduce the compliance problem |
| 0:30–1:00 | Show the three input documents |
| 1:00–1:40 | Upload documents and submit the job |
| 1:40–2:20 | Demonstrate background processing |
| 2:20–3:20 | Explain PF and ESIC verification results |
| 3:20–4:10 | Highlight amount mismatches, name mismatches, and missing records |
| 4:10–4:40 | Download and inspect the Excel report |
| 4:40–5:00 | Explain matching rules and known limitations |

The demonstration should use the bundled sample data and show the complete workflow from document upload to report download.

---

## Important Notes

- No paid API keys or external AI services are required.
- The application runs locally.
- The matching engine uses deterministic rules and configurable fuzzy matching.
- Matching thresholds can be adjusted through `matching_rules.json`.
- The application prefers manual review over potentially incorrect compliance matches.
- Never commit real employee information or confidential statutory documents to a public Git repository.

**Developed as part of the Prozo Entrepreneur in Residence (Agentic AI) – November 2026 Case Study Assignment.**
