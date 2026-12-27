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
| Groceries | any | `carrefour`, `colruyt`, `lidl`, `jumbo`, `albert heijn`, `delhaize`, `aldi`, `foodbag`, `too ?good ?to ?go`, `crf[ -]?(express\|mkt\|market\|hyper)`, plus abroad `kaufland`, `mercadona`, `pingo doce`, `auchan`, `leclerc`, `intermarch`, `monoprix`, `franprix`, `supermaerkt` and the short words `penny`, `rewe`, `billa`, `hofer`, `edeka` | Carrefour is often abbreviated `CRF`; `CRF Express` is Carrefour Express. Exclude notes that also describe a restaurant, pharmacy, parking or IKEA. Match the short words on the name only, with word boundaries. |
| Food & Drink | expense | `mc ?donald`, `kfc`, `pizza ?hut`, `domino`, `deliveroo`, `uber\s*\*?\s*eats`, `takeaway\.com`, `justeat`, `starbucks`, `burger king`, `exki`, `food\.bolt`, `shake shack`, `autogrill`, `serunion`, `eurest`, `pastelaria`, `caf[eé]`, plus words `restaurant`, `resto`, `bistro`, `brasserie`, `pizzeria`, `sushi`, `kebab`, `frituur`, `taverne`, `steakhouse` | Exclude notes naming a supermarket. IKEA food is Food & Drink; other IKEA is Shopping. Generic words need a preview: a single hit can be a bakery or a shop. Restaurant-looking names without a keyword stay uncategorized. Fast-food store codes in card exports have a fixed shape (Burger King is `BK <store number> <location code>`, a 4 to 5 digit number plus a 3 to 6 character code): match the shape with `^` and `$` (`^bk [0-9]{4,5} [0-9a-z]{3,6}$`), so a code of any other shape stays a question. Verify a new store number against the chain's public store locator before widening the shape. |
| Shopping | expense | `bol\.?com`, `amazon`, `amzn`, `zalando`, `coolblue`, `mediamarkt`, `fnac`, `alternate`, `hema`, `jysk`, `primark`, `uniqlo`, `decathlon`, `vanden ?borre`, `nike\.com`, `adidas`, `ikea`, `etsy`, `h&m`, `c&a`, `torfs`, `apple\.com/be`, `microsoft\*store` | IKEA rule excludes `FOOD`. Card exports abbreviate (`AMAZ*`, `HM BE<digits>`); preview each abbreviation. |
| Home Improvement | expense | `brico`, `gamma`, `hornbach` | Use word boundaries for short names. |
| Utilities | expense | `proximus`, `telenet`, `mobile vikings`, `luminus`, plus the owner's water and waste utilities | Exclude supermarket notes. Local utilities come from the policy. |
| Subscriptions | expense | `icloud`, `spotify`, `netflix`, `disney\s*plus`, `apple\.com/bill`, `aws emea`, `amazon web services` | Fixed-price vendor subscriptions use a pinned amount, with the variable charges in a separate rule using `!=`. |
| Transportation & Parking | expense | `parking`, `q[- ]park`, `be-mobile`, `nmbs`, `sncb`, `arrive belgium`, `uber\s*\*?\s*trip`, `(^\|[^.])bolt\.eu`, `carwash`, motorway operators such as `cofiroute` and `sanef`, tolls (`asfinag`, `autocesta`), `parkhaus`, `parkplatz`, `parkomat`, `plugsurfing`, `allego`, car rental (`avis`, `europcar`, `hertz`, `sixt`), `taxi` | Exclude cash withdrawals and supermarket notes. `food.bolt.eu` is Food & Drink, hence the `bolt.eu` guard. Match `taxi` and similar generic words on the name only. Fuel stations, toilet fees and rest stops are ambiguous: leave them uncategorized until the owner decides (a common decision is Travel, see below). Parking labels abbreviate to a place plus lot code (`<place> P1`, `P02 - <place>`): match a word of 4+ letters directly followed by a space and `p[0-9]{1,2}$`, and anchor `^p[0-9]{2}` plus a dash and a space. A bare lot-code suffix without the 4-letter word also hits pay-toilet labels such as `WC P1`. Municipal parking descriptors such as `^bng\*gem\.` are parking. A venue name alone (exhibition centre, mall) can be a car park, a ticket or the caterer: ask the owner per venue, then anchor the exact label. A very small charge under a hotel's name (a few euros) is usually parking or a drink rather than a stay, and the same chain can also be a Travel stay: ask per hotel, then anchor the exact card label so stays are not affected. Transit authorities, bike and scooter hire, ferries and rideshare names on a trip are Transportation & Parking: add the exact operator names (a metro or bus authority, a regional rail operator, an EV network). Keep a name such as `lyft` or `uber` out of the shared rule while another account still carries it unreviewed, and `uber` alone can also be food delivery. A foreign electricity-supplier descriptor charged while the owner was travelling is probably EV charging; treat it as Transportation & Parking only after the owner confirms, and anchor the exact descriptor. |
| Travel | expense | `brussels airlines`, `ryanair`, `easyjet`, `klm`, `eurostar`, `booking\.com`, `hilton`, `radisson`, `sheraton`, `wizz ?air`, `tuifly`, `air france`, `finnair`, `lufthansa`, `vueling`, `transavia`, `alaska air`, `airbnb`, `marriott`, `expedia`, `hostelworld`, and a generic `hotel` word | Exclude parking notes. For the generic `hotel` word use a lookahead excluding rest, caf, bar and spa so hotel bars and spas stay unmatched. If the owner decides that trip-related micro-spend is Travel, add name-anchored patterns for pay toilets (`^2theloo`, `^wc [a-z0-9]`), motorway rest stops (`raststaette`, `rastan\.`), travel eSIM sellers (`airalo`, `saily`), airport labels (`^brussels ?airport`, `^schiphol$`) and fuel-station chains (`^(esso\|aral)[ ]`, `^shell( \|$)`, `^bp [a-z]`, `^total$`). Match fuel brands on the name only: EV-charging direct debits mention them in their notes. Portuguese motorway service areas appear as `A S <place>` (Area de Servico: fuel and rest stops, not tolls); add the exact place names, never a generic `^a s [a-z]+$`, which also matches drugstore chains. Nayax descriptors (`NYA*`, `NYX*`) are shared by pay toilets and vending machines (vending is Food & Drink): add only exact descriptors the owner confirmed. Compound names such as `seehotel` do not match the word-boundary `hotel` pattern, and `hotel & spa` names are excluded by its spa lookahead: add both by name. |
| Healthcare | expense | `apotheek`, `farmapunt`, `medisch`, `mondzorg`, `klinisch labo`, `tandarts`, `huisarts`, `ziekenhuis`, `hospital` | Exclude supermarket notes. Health-fund reimbursements are `income` rows named after the fund. When a pharmacy's name is also a restaurant's name elsewhere, match name plus town (`<name> <town>`), never the bare name. |
| Insurance | expense | `ziekenfonds`, `zorgkas`, health fund names, insurer names | Health-fund contributions are `expense`; their reimbursements are Healthcare `income`. |
| Taxes | expense | `fod financi`, `vlaamse belastingdienst`, `onroerende voorheffing`, `verkeersbelasting`, and when the owner decides so, the federal justice service (`fod justitie`, `fps justice`) | Explicit tax and government-fee payments only. Debit-card lines embed the body's name mid-string, so match `fod justitie` unanchored. The same body can show up as old rows mislabelled Investment Contributions or Fees. |
| Services | expense | exam and certification providers: `kryterion`, `webassessor`, `pearson ?vue`, `prometric` | Proctored exam and certification fees; the owner chose Services because there was no Education category. Search the whole ledger first: usually only a few rows, sometimes on other accounts. |
| Pets (owner-created category) | expense | `zooplus`, `onlinepets`, `dierenarts` | A clinic or shop name shared by several businesses needs the owner to say which one; then match the name only so notes of household contributions never trigger it. |
| Mortgage / Rent | expense | `woningkrediet`, `home loan repayment` | Outflows only. |
| Cash | expense | `geldopneming`, `geldafhaling`, `geldopname`, `cash withdrawal`, `atm withdrawal`, and card-export cash-advance principals (`^(cash\|atm) [a-z]`, `^belfius[0-9]{6,}$`) | Excluded from every transport or merchant rule that could match an ATM location. Anchor card-export patterns so merchants starting with these words do not match. |
| Fees | expense | bank package names (`kbc[- ]plusrekening`, `kbc[- ]basisrekening`), `extra revolut card`, `^kbc card fee` | Bank-specific. The card fee row accompanying a cash advance is Fees while its principal is Cash. |
| Entertainment | expense | `kinepolis`, `sportpaleis`, `steam ?games`, `ticketmaster`, `viator`, `cdkeys`, `eneba`, plus spa and thermal-bath labels (`thermen`, `badhuis`) when the owner files them here, and sightseeing boat cruises and landmark-bridge or observation-deck tickets | Exclude restaurant notes. Anchor event-organizer descriptors (a PayPal `*<organizer>` label) instead of the bare venue name: a trade-fair name also matched its car park and its caterer. |
| Sports & Fitness | expense | `basic[- ]?fit`, `fitness`, `fitcenter` | |
| Cleaning | expense | `dienstencheques` (service vouchers) | Exclude mixed charging-card reimbursements. |
| Gifts & Donations | expense | explicit words only: `cadeau`, `happy birthday` | Never from an amount or a person's name. |
| Income | **income only** | exact payer names from the policy's `income_payers` | Employer, payroll and staffing payees. A positive receipt from a person, exchange or unknown sender is not Income by default. |
| Crypto (owner-approved reporting category) | income, transfer | exact source name, for example `^transfer from revolut digital assets europe ltd$` | Only after the owner chooses this reporting treatment. Independently verify `classification = income` on every current match; a transfer type does not prove direction. Set the category only, preserve saved links and movement kinds, and do not interpret gross movements as realized or taxable gains. |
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
- A new, manually created credit-card account arrived with hundreds of
  classifier-guessed categories, many of them a Shopping fallback on
  restaurants and fuel stations. Rules fixed about two thirds of the rows;
  the rest needed individual review and, when unclear, clearing.
- A rule addition that looked harmless matched a trade-fair venue's car park
  and caterer next to the ticket it was written for. Simulate additions
  against the whole export first and look at every newly matching row and
  every row matching two categories.
- Per-condition values are limited to 200 characters, so long merchant
  alternations must be split into several conditions (see `SKILL.md`).
- A pattern anchored with `^` for card-export names missed the same merchant
  on a bank account, where the debit-card line buries the name mid-string, and
  left wrong legacy labels (Investment Contributions, Fees) in place. Preview
  the unanchored form across every account before choosing the anchor.
- A payment-processor prefix (`Mol*`, `NYX*`, `PayPal *`) looked like a
  merchant family but covers unrelated merchants and categories. Generalizing
  a hand-set row means exact descriptors, not the prefix.
- An owner's choice to file a pharmacy or mixed retailer under Groceries, or
  a venue charge under dining, parking or Travel, is a private reporting
  preference. Do not turn it into a universal business classification. Keep
  short codes and processor labels exact and recheck conflicting new context.
- A gaming seller supplied hardware as well as games. Keep confirmed physical
  purchases separate with descriptor, amount and currency evidence; never
  change every transaction from that seller to Shopping.
- A one-off desktop utility purchase is not a subscription merely because
  the seller also offers recurring products. Use the confirmed product and
  billing purpose, not the processor prefix.
