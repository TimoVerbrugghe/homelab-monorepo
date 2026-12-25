# Rule catalog

Public-safe starting patterns for Sure rules, distilled from a full
recategorization of a Belgian household's KBC and Revolut accounts. These are
well-known chains, payment rails and bank wording only. Owner-specific values
(local merchants, employers, savings account numbers, protected phrases) come
from the private policy. Verify every pattern in a preview; do not assume it
suits another bank or language.

## Rule shape

- Condition: a compound `or` of `transaction_name` and `transaction_notes`
  `matches_regex` conditions with the same case-insensitive pattern, because
  the merchant may be in either field.
- Word boundaries for short or ambiguous words: `(^|[^a-z])word([^a-z]|$)`.
- Add a `not_like` condition on `transaction_notes` for each protected note
  phrase from the policy.
- Add `transaction_type` when direction matters (see the table).
- Add an exclusion lookahead for mixed-purpose notes (see `SKILL.md`).
- One rule per category family; extend instead of duplicating. Do not scope to
  accounts.

## Patterns by category

| Category | Type | Patterns (case-insensitive) | Exclusions and notes |
| --- | --- | --- | --- |
| Groceries | any | `carrefour`, `colruyt`, `lidl`, `jumbo`, `albert heijn`, `delhaize`, `aldi`, `foodbag`, `too ?good ?to ?go`, `crf[ -]?(express\|mkt\|market\|hyper)` | Carrefour is often abbreviated `CRF`; `CRF Express` is Carrefour Express. Exclude notes that also describe a restaurant, pharmacy, parking or IKEA. |
| Food & Drink | expense | `mc ?donald`, `kfc`, `pizza ?hut`, `domino`, `deliveroo`, `uber\s*\*?\s*eats`, `takeaway\.com`, `justeat`, `starbucks`, `burger king`, `exki`, plus words `restaurant`, `resto`, `bistro`, `brasserie`, `pizzeria`, `sushi`, `kebab`, `frituur`, `taverne`, `steakhouse` | Exclude notes naming a supermarket. IKEA food is Food & Drink; other IKEA is Shopping. Generic words need a preview: a single hit can be a bakery or a shop. |
| Shopping | expense | `bol\.?com`, `amazon`, `amzn`, `zalando`, `coolblue`, `mediamarkt`, `fnac`, `alternate`, `hema`, `jysk`, `primark`, `uniqlo`, `decathlon`, `vanden ?borre`, `nike\.com`, `adidas`, `ikea` | IKEA rule excludes `FOOD`. |
| Home Improvement | expense | `brico`, `gamma`, `hornbach` | Use word boundaries for short names. |
| Utilities | expense | `proximus`, `telenet`, `mobile vikings`, `luminus`, plus the owner's water and waste utilities | Exclude supermarket notes. Local utilities come from the policy. |
| Subscriptions | expense | `icloud`, `spotify`, `netflix`, `disney\s*plus` | Fixed-price vendor subscriptions use a pinned amount, with the variable charges in a separate rule using `!=`. |
| Transportation & Parking | expense | `parking`, `q[- ]park`, `be-mobile`, `nmbs`, `sncb`, `arrive belgium`, `uber\s*\*?\s*trip`, `bolt\.eu`, `carwash`, motorway operators such as `cofiroute` and `sanef`, EV charging | Exclude cash withdrawals and supermarket notes. |
| Travel | expense | `brussels airlines`, `ryanair`, `easyjet`, `klm`, `eurostar`, `booking\.com`, `hilton`, `radisson`, `sheraton` | Exclude parking notes. |
| Healthcare | expense | `apotheek`, `farmapunt`, `medisch`, `mondzorg`, `klinisch labo` | Exclude supermarket notes. Health-fund reimbursements are `income` rows named after the fund. |
| Insurance | expense | `ziekenfonds`, `zorgkas`, health fund names, insurer names | Health-fund contributions are `expense`; their reimbursements are Healthcare `income`. |
| Taxes | expense | `fod financi`, `vlaamse belastingdienst`, `onroerende voorheffing`, `verkeersbelasting` | Explicit tax payments only. |
| Mortgage / Rent | expense | `woningkrediet`, `home loan repayment` | Outflows only. |
| Cash | expense | `geldopneming`, `geldafhaling`, `geldopname`, `cash withdrawal`, `atm withdrawal` | Excluded from every transport or merchant rule that could match an ATM location. |
| Fees | expense | bank package names (`kbc[- ]plusrekening`, `kbc[- ]basisrekening`), `extra revolut card` | Bank-specific. |
| Entertainment | expense | `kinepolis`, `sportpaleis` | Exclude restaurant notes. |
| Sports & Fitness | expense | `basic[- ]?fit`, `fitness`, `fitcenter` | |
| Cleaning | expense | `dienstencheques` (service vouchers) | Exclude mixed charging-card reimbursements. |
| Gifts & Donations | expense | explicit words only: `cadeau`, `happy birthday` | Never from an amount or a person's name. |
| Income | **income only** | exact payer names from the policy's `income_payers` | Employer, payroll and staffing payees. A positive receipt from a person, exchange or unknown sender is not Income by default. |
| Investment Contributions | expense | `bolero`, `degiro` as whole words | Outflows only. Confirmed broker transfers have the `investment_contribution` movement kind; the category alone proves nothing. |
| Savings | expense, transfer | `naar`, `automatisch sparen`, `transfer to` followed on the same line by an owned savings IBAN from the policy | The name of a third party's savings account is not an owned account. |
| Loan Payments | expense, transfer | policy `pinned_amount_rules`: standing-order wording plus an explicit loan description plus the confirmed amount | Never from the amount alone. |
| Family Account | any | policy `protected_note_phrases` only | Do not label all payments with the joint account holder's name. |

## Pitfalls seen in practice

- A broad rule on a joint-account holder's name labelled hundreds of ordinary
  purchases as household contributions. Match the confirmed note phrase, not
  the name.
- Legacy imports labelled most of a ledger as Investment Contributions,
  including salary, card purchases and direct debits. Re-derive categories
  from evidence; keep only confirmed broker transfers.
- A positive amount, a payee named like an employer, or an income-sounding
  note on an `expense` row is not Income.
- Card settlements, currency exchanges, prepaid top-ups and Revolut balance
  moves are movements. Do not categorize them as spending; see
  [review and reporting](./review-and-reporting.md).
