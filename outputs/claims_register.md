# Claims Register — Jhelum Store, 2026 (VALIDATED)

Every claim from the AI draft (`outputs/draft_claims.md`, labelled
UNVERIFIED) re-checked against the database and independently
against the raw CSVs. PASS means the draft's number survived the
check; FAIL means it did not, and the correction states the true
number. Four of the ten claims failed.

**Result: 6 PASS / 4 FAIL.**

| Claim | Draft said | True value | Verdict | Correction |
|---|---|---|---|---|
| C1 Total net revenue 2026 | PKR 4,683,482 | PKR 4,462,886 | **FAIL** | The draft quoted the list total PKR 4,683,482 — it never subtracted discounts (PKR 26,885) or returns (PKR 193,710). True net revenue is PKR 4,462,886, PKR 220,596 lower than the draft. |
| C2 Second-half growth | +3.3% | +3.3% | **PASS** | Confirmed: H2 net revenue PKR 2,267,194 beat H1 PKR 2,195,693 by 3.3%. |
| C3 Top category | Groceries | Electronics | **FAIL** | Groceries has the most sale lines (291 of 753), but Electronics earns the most money — PKR 1,879,092 of net revenue against Groceries' PKR 868,023. Lines are not money. |
| C4 Best month | December 2026 | March 2026 | **FAIL** | December made PKR 408,065; March 2026 made PKR 498,736 — the year's best month by PKR 90,671. The draft assumed the latest month was the best. |
| C5 Biggest channel | Online (by orders) | Online (by orders) | **PASS** | True on orders — Online took 249 orders against the Store's 203. But on money the Store leads: PKR 2,560,396 against Online's PKR 1,902,491. Online baskets are smaller; 'biggest channel' depends on the question. |
| C6 Discount effect | PKR 6,184 | PKR 3,542 | **FAIL** | Discounted lines average PKR 3,542 per line — less than full-price lines at PKR 6,566. Discounts go mostly to cheap Groceries lines, so they pull the average down, not up. The draft quoted the overall average (PKR 6,184) as if it were the discounted average. |
| C7 Weekday vs weekend | 78.5% | 78.5% | **PASS** | Confirmed: weekdays carry 78.5% of net revenue; weekends 21.5%. |
| C8 Returns rate | 4.2% | 4.2% | **PASS** | Confirmed: returns are 4.2% of gross sales — below 5%. That is PKR 193,710 of PKR 4,656,597 gross. |
| C9 Highest-margin category | 35.8% | 35.8% | **PASS** | Confirmed: Clothing has the highest gross margin at 35.8%. |
| C10 Repeat customers | 78.4% (Dec) | 78.4% (Dec) | **PASS** | Confirmed: the repeat rate rose from 0% in January to 78.4% in December. |

## What the four failures have in common

Three of them are the same mistake in different clothes: the draft
counted the wrong thing — list price instead of money kept (C1),
sale lines instead of revenue (C3), the latest month instead of
the best month (C4). The fourth (C6) quoted an average for the
wrong group. None of them is a rounding error; all four change
what a manager would do next.
