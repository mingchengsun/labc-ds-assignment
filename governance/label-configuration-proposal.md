# Label Configuration Proposal

> Map the scanned content to the four labels (Public / Internal / Confidential / Restricted)
> and the eight descriptors. Propose auto-labelling rules and Copilot scoping for go-live.
> Ground each choice in the provided deck.

## Label mapping

| Label            | Typical Content                                                                          |
| ---------------- | ---------------------------------------------------------------------------------------- |
| **Public**       | Published reports, approved media releases, Assembly website content                     |
| **Internal**     | Meeting notes, project plans, internal training materials                                |
| **Confidential** | HR records, vendor contracts, draft budgets, financial documents                         |
| **Restricted**   | Leadership briefings, legal opinions, closed-door proceedings, active security incidents |

**Descriptors (Confidential / Restricted only):**

* People
* Proceedings
* Legal
* Commercial
* Financial
* Audit
* Security
* Member Support

---

## Auto-labelling rules

* **Confidential – People:** SINs, credit card numbers, employee records, HR documents, or 10+ PII matches.
* **Confidential – Financial:** Budgets, invoices, expense reports, procurement card data.
* **Confidential – Commercial:** Procurement proposals, vendor contracts, bid evaluations.
* **Confidential – Audit:** Audit reports, compliance reviews, investigation findings.
* **Confidential – Security:** API keys, passwords, connection strings, or other security-sensitive information.
* **Restricted – Proceedings:** In camera, privileged, pre-tabling, leadership, or committee material.
* **HR libraries:** Automatically apply **Confidential – People**.

---

## Copilot and agent scoping

| Label        | Copilot                       |
| ------------ | ----------------------------- |
| Public       | Included                      |
| Internal     | Included                      |
| Confidential | Included (permission-trimmed) |
| Restricted   | Excluded                      |

Recommended actions before go-live:

* Remove anonymous sharing links.
* Review externally shared Confidential content.
* Apply recommended labels before enabling Copilot.
* Re-run the content scan after remediation.

---

## Sample-document labels

| Document                    | Label        | Descriptor  | Reason                                                                                                 |
| --------------------------- | ------------ | ----------- | ------------------------------------------------------------------------------------------------------ |
| leadership_pack_draft.txt   | Restricted   | Proceedings | Contains in camera proceedings and draft executive information intended only for named senior leaders. |
| procurement_card_review.txt | Confidential | Audit       | Contains internal audit findings and recommendations that have not been finalized or shared.           |
| media_release_approved.txt  | Public       | N/A         | Approved for public release and intended for publication on the Assembly website.                      |
