# Financial Fraud Detection

I studied accounting before I moved into quantity surveying, and the
Beneish M-Score is the model that stuck with me. It does not read the
notes to the accounts or listen to management explain themselves. It just
compares this year with last year across eight ratios, and asks whether
the pattern looks like the pattern of companies that were caught cooking
their books.

This tool runs that screen, explains each index in plain words, and adds
a second check: which companies look odd next to the rest of the sample
you loaded. It is a learning model with simplified assumptions. It is not
financial advice, it does not use live market data, and a flag is a prompt
to look closer, never a finding of fraud.

The sample data is made up: 12 invented Singapore sounding companies, two
years of figures each, amounts in SGD thousands. Six are meant to look
ordinary, two sit in the grey zone, and four carry the classic pattern.
Any resemblance to a real company is coincidence.

## Run it

Python 3.10 or newer, standard library only. From the repo root:

```bash
python3 -m financial_fraud_detection rank
python3 -m financial_fraud_detection score Clementi
python3 -m financial_fraud_detection explain
python3 -m financial_fraud_detection validate
python3 scripts/demo.py
```

With no file argument it reads `data/sample_companies.json`. Pass your
own JSON or CSV file instead. `rank` takes `--format text`, `md`, `csv`
or `json`, and `--fail-on-flag` makes it exit 1 when any company is
flagged, which is handy in a script. `score` takes a company name or part
of one, and `--format text`, `md` or `json`.

Exit codes: 0 is fine, 1 means `--fail-on-flag` found a flagged company,
2 means bad input.

## What the sample shows

| Rank | Company | M-Score | Probability | Verdict | Peer flags |
| ---: | --- | ---: | ---: | --- | ---: |
| 1 | Clementi Consumer Electronics | -0.59 | 27.7% | FLAGGED | 5 |
| 2 | Apex Marine Services | -0.90 | 18.3% | FLAGGED | 4 |
| 3 | Jurong Industrial Holdings | -1.02 | 15.3% | FLAGGED | 4 |
| 4 | Serangoon Textiles | -1.61 | 5.4% | FLAGGED | 1 |
| 5 | Pioneer Packaging | -1.91 | 2.8% | watch | 0 |
| 6 | Northgate Software | -1.96 | 2.5% | watch | 0 |
| 7 | Orchid Pharma Supplies | -2.34 | 1.0% | clear | 0 |
| 8 | Bukit Timah Furniture | -2.37 | 0.9% | clear | 0 |
| 9 | Kallang Logistics | -2.40 | 0.8% | clear | 0 |
| 10 | Harbourline Foods | -2.43 | 0.8% | clear | 0 |
| 11 | Tanjong Retail Group | -2.44 | 0.7% | clear | 0 |
| 12 | Meridian Components | -2.49 | 0.6% | clear | 0 |

Flagged means above -1.78. Watch means between -2.22 and -1.78. Clear
means below -2.22. A company with no change on last year and profit
backed by cash scores -2.48, so the six clear companies sit right where
you would expect honest, steady accounts to sit.

Clementi Consumer Electronics is the worst of the sample, and the detail
view shows why. Sales grew 42%, but receivables more than doubled as a
share of sales (DSRI 2.10). Profit ran far ahead of operating cash flow
(TATA 0.086, where near zero is healthy). Depreciation slowed sharply
(DEPI 1.86) and soft assets piled up (AQI 1.45). Against a neutral
company, DSRI alone added +1.01 to its score, accruals added +0.40 and
sales growth added +0.37.

Northgate Software is the honest warning in the sample. It grew sales
22% with receivables creeping up, so it lands in the watch zone at -1.96
even though nothing in its figures is extreme. That is the known weakness
of this model: it treats growth as suspicion. A real fast growing company
can flag, and plenty of flagged companies in studies of this model turned
out to be clean. Read the score as "check these accounts first", not as
an accusation.

## The eight indices

```text
M = -4.84 + 0.920 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI
    + 0.115 DEPI - 0.172 SGAI - 0.327 LVGI + 4.679 TATA
```

- **DSRI**, days sales in receivables: are receivables growing faster
  than sales? Booked sales that never turn into cash show up here first.
- **GMI**, gross margin: above 1 means the margin got worse, which is
  pressure to dress the numbers up. Note the flagged sample companies
  score below 1 here because their reported margins improved. The other
  indices more than make up for it.
- **AQI**, asset quality: above 1 means more of the balance sheet is soft
  assets, where expenses get parked to flatter profit.
- **SGI**, sales growth: growth is not wrongdoing, but fast growers face
  pressure to keep growing, and the model prices that pressure in.
- **DEPI**, depreciation: above 1 means assets are depreciated more
  slowly than last year, lifting profit with no cash changing hands.
- **SGAI**, selling and admin costs as a share of sales: a sharp fall
  while sales jump can mean costs are being deferred or capitalised.
- **LVGI**, leverage: rising debt means tighter covenants and more
  pressure. It carries a small negative weight, so it is context more
  than a driver.
- **TATA**, total accruals to total assets: profit minus operating cash
  flow, scaled by assets. The strongest single warning in the model.

The probability column is the score read through the normal cumulative
distribution, Phi(M). It is the model's own arithmetic, not a measured
chance that a given company committed fraud.

## The peer anomaly check

The M-Score uses fixed coefficients fitted on 1990s manipulators. The
second pass asks who looks odd next to the companies you actually loaded,
using a robust z-score from the median and median absolute deviation, so
one wild company cannot drag the average around and hide itself. A
measure counts as a peer flag at an absolute z-score of 2.5 or more.
There is a floor on the spread used, because in a small tidy sample half
the companies can share nearly the same index value, and without a floor
a modest gap produces a silly z-score of 14.

In the sample, every flagged company has at least one peer flag and no
clear company has any. That agreement is partly by construction, since I
wrote the sample. With real accounts and 12 companies it would mean much
less. The check gets more useful as the sample grows.

## Your own data

JSON: a list of companies, or an object with a `companies` list. Each
company has `name`, `sector`, `prior` and `current`. Each year holds
`sales`, `receivables`, `cogs`, `current_assets`, `ppe`, `securities`,
`total_assets`, `depreciation`, `sga`, `current_liabilities`,
`long_term_debt`, `net_income` and `cash_flow_ops`. Securities can be
left out and defaults to zero.

CSV: one row per company, `name` and `sector` columns, then one column
per figure prefixed `prior_` or `current_`, for example `prior_sales`
and `current_sales`.

Amounts can be in any currency and unit as long as one company is
consistent across both years. The indices are ratios, so the unit
cancels. The loader checks the figures add up: sales and assets above
zero, cost of goods sold below sales, and current assets plus PPE plus
securities no more than total assets. Bad rows are rejected with the
company name and the figure that failed, not a stack trace.

## Honest limits

- This is a screen fitted on a particular era and market. It cannot see
  anything two years of headline figures do not show: no notes, no audit
  opinion, no related party transactions, no cash flow detail beyond one
  operating cash flow line.
- Net income stands in for income from continuing operations in TATA,
  which is what the original model uses. For a company with large
  discontinued items that difference matters.
- Financial companies do not fit this model well. Banks and insurers have
  a different balance sheet shape, and the original research excluded
  them.
- Two years is the minimum. One odd year, a big acquisition, or a change
  in accounting policy can move several indices at once for honest
  reasons.
- The sample is invented and the separation in it is cleaner than real
  accounts ever are. Do not read the sample accuracy as model accuracy.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests cover hand calculated indices, the neutral company score of
-2.48, the verdict thresholds, the robust z-score and its spread floor,
the sample verdict counts, JSON and CSV loading, rejected bad figures,
and every CLI command including exit codes. They also check that no long
dashes appear in the reports or this README.

## Layout

```text
financial_fraud_detection/
  model.py     input data, JSON and CSV loading, validation
  beneish.py   the eight indices, M-Score, verdicts, drivers
  anomaly.py   peer robust z-score check
  report.py    text, Markdown, CSV and JSON reports
  cli.py       rank, score, explain, validate
data/sample_companies.json   12 made up companies
scripts/demo.py              ranking plus the riskiest company in detail
scripts/make_sample_data.py  rebuilds the sample data
examples/                    sample ranking and detail reports
tests/                       unittest suite, pytest compatible
```

MIT licensed. Built by Sriram Balasubramanian as part of a finance
portfolio: accounting first, then the machine learning habit of showing
the working and stating the limits.
