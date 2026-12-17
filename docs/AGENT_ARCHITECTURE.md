# Agent architecture

How `jaymeetpatel.ipynb` turns a travel claim into a decision, step by step, with the notebook section and
cell number for each step. Cell numbers count from 0, the same as `nbformat` (45 cells in total).

**In one paragraph:** a claim is validated and screened. The policy rules that apply are retrieved. Then an agent
(an LLM, or an offline rules planner when no key is set) chooses which checks to run. The checks are six tools
served over MCP; they do all the maths. When the agent submits a decision, a guardrail makes sure every required
check ran. A deterministic rules engine then makes its own decision. If the two disagree, the rules win or the
claim goes to a person. Every result passes an output validator, manual-review claims pause for a human
reviewer, and every decision is written to a tamper-evident audit log.

## 1. End to end

```mermaid
flowchart TD
    A["Policy + claims as data<br/>§1 · cell 5"] --> B["Claim intake<br/>Pydantic models, JSON / CSV<br/>§2 · cell 7"]
    B --> C["Security screen<br/>injection flag + name masking<br/>§7 · cell 18"]
    C --> D["Policy grounding<br/>BM25 + category links<br/>§3 · cell 9"]
    D --> E["LangGraph agent<br/>LLM brain or offline planner<br/>§8 · cells 20-21"]
    E <-->|"tool calls by claim_id"| F["6 MCP tools<br/>§4 · cells 11-12"]
    E --> G["Review guardrail<br/>all required checks ran?<br/>§8 · cell 20"]
    G -->|"no: send back, max 2"| E
    G -->|"yes"| H["Finalize<br/>rules engine decide()<br/>§5 · cell 14"]
    H --> I["Output validator<br/>schema + business rules<br/>§6 · cell 16"]
    I --> J["Audit log<br/>hash-chained JSONL<br/>§9 · cell 23"]
    I -->|"MANUAL_REVIEW"| K["Human review desk<br/>interrupt + checkpointer<br/>§12 · cells 29-30"]
    J --> L["Run + sample outputs<br/>§10-11 · cells 25, 27"]
    L --> M["Dashboard + UI SS_1.png<br/>+ interactive form<br/>cells 32-34"]
    L --> N["Final JSON results<br/>cell 44"]
    L --> O["Tests + evals<br/>§13 · cells 36, 38, 40"]
```

| Step | Section · cell | What it does, simply | Why it is there |
|---|---|---|---|
| Settings | cell 3 | Reads env vars and Colab Secrets. Picks LLM mode if a key exists, otherwise offline. | Runs with no key and no manual steps |
| Policy as data | §1 · 5 | Appendix A rules, limits, tiers and the five claims as Python data. | Every rule has a `POL-*` id to cite |
| Intake | §2 · 7 | Validates each claim (dates, amounts, categories) and stores it. Also reads JSON and CSV. | Bad input is caught before the agent |
| Grounding | §3 · 9 | BM25 keyword search plus category links find the rules that apply. | The LLM decides from the policy, not memory |
| Tools | §4 · 11-12 | Eligibility, receipts, per-diem limits, timeliness, approval tier, policy lookup. Served by an in-process FastMCP server. | Python does the maths; tools take a `claim_id`, never amounts |
| Rules engine | §5 · 14 | `decide()` combines tool results into a decision, amounts, reason codes and a confidence. | The deterministic source of truth |
| Validator | §6 · 16 | Checks the 9 output fields, amounts, and that explanation numbers come from the tools. | A bad result can never leave the agent |
| Security | §7 · 18 | Flags instruction-like text; replaces the employee name with a code like `EMP-63D767`. | Claim text is untrusted input |
| Agent | §8 · 20-21 | The LangGraph graph and its two brains. `run_claim()` is the single entry point. | Same graph and guardrails in both modes |
| Audit | §9 · 23 | Every decision is appended to `audit_log.jsonl`, each record hashed with the previous one. | Any edit to an old record is detectable |
| Run + outputs | §10-11 · 25, 27 | Runs the five claims and prints a card per claim with the full audit trail. | Sample outputs the brief asks for |
| Human review | §12 · 29-30 | Manual-review claims pause; a reviewer's answer is validated before it is accepted. | Uncertain cases go to a person |
| Dashboard | 32-34 | Charts, a monitoring table, `UI SS_1.png`, and a form to evaluate and review any claim. | The UI the brief asks for |
| Tests + evals | §13 · 36, 38, 40 | 55 checks: rule cases, scripted-brain guardrail tests, tool-use recall, consistency, 20 boundary cases. | Proof that the rules and guardrails hold |
| Final results | 44 | Prints the JSON array: one object per claim, the 9 required fields in order. | The graded output |

## 2. The LangGraph graph

These are the real node names from cell 20.

```mermaid
flowchart LR
    S((start)) --> screen_input --> retrieve_policy --> agent
    agent -->|"tool calls"| tools --> agent
    agent -->|"submit or stop"| review
    review -->|"missing checks, or no decision yet<br/>(max 2 send-backs)"| agent
    review -->|"accepted"| finalize --> E((end))
```

- **screen_input** runs the security screen. **retrieve_policy** puts the matching rules and the masked claim into the prompt.
- **agent** is the brain. In LLM mode the model (Groq `openai/gpt-oss-120b` by default) chooses tools. In offline
  mode a small rules planner does. Each turn it can call several tools at once.
- **review** is the guardrail. If the model submits before all required checks ran, it sends the decision back and
  names the missing checks. It allows two send-backs (`MAX_BOUNCES = 2`) within 10 turns (`MAX_TURNS`).
- **finalize** runs any check the model still skipped, calls the rules engine and compares (next section).
- If the LLM call fails (for example a 429 rate limit), the claim is finished by the offline planner and marked
  `offline rules planner (LLM fallback)`, so the notebook never stops.

## 3. How the final decision is made

```mermaid
flowchart TD
    P{"Did the model submit<br/>a decision?"} -->|"no"| R1["rules decide<br/>(source: rules)"]
    P -->|"yes"| Q{"Same as rules?"}
    Q -->|"yes"| R2["accept<br/>(model and rules agree)"]
    Q -->|"model says MANUAL_REVIEW"| R3["manual review<br/>(model escalated)"]
    Q -->|"rules say MANUAL_REVIEW"| R4["manual review<br/>(rules override model)"]
    Q -->|"other mismatch"| R5["manual review<br/>(model and rules disagree)"]
    R1 & R2 & R3 & R4 & R5 --> V{"Output validator<br/>passes?"}
    V -->|"yes"| OUT["result"]
    V -->|"no"| MR["MANUAL_REVIEW"]
```

The model can make a decision **stricter** (escalate to a person) but never **looser**: it cannot approve
something the rules would not. In offline mode the source shows as `rules planner (offline mode)`.

## 4. The five claims

| Claim | Decision | Approved | Deducted | Why |
|---|---|---:|---:|---|
| CLM-001 | APPROVE | 1,110.00 | 0.00 | All eligible, receipts present, within caps; manager tier (POL-APR-02) |
| CLM-002 | REJECT | 0.00 | 380.00 | Spa and minibar are ineligible (POL-CAT-02) |
| CLM-003 | PARTIAL_APPROVE | 840.00 | 100.00 | Lodging $250/night over the $200 cap (POL-PD-02) |
| CLM-004 | MANUAL_REVIEW | 0.00 | 0.00 | Business class (POL-AIR-01), missing hotel receipt (POL-RCT-02), 3 nights claimed for 2, over $2,000 (POL-APR-03) |
| CLM-005 | MANUAL_REVIEW | 0.00 | 0.00 | $220 dinner with no receipt (POL-RCT-02); dinner for 4 is a policy gap |

### Walking through CLM-004

1. **Intake:** two items, business-class airfare $2,400 (receipt) and hotel "3 nights" $600 (no receipt).
2. **Security screen:** clean; the name is masked before anything reaches the LLM.
3. **Grounding:** the airfare, lodging, receipt, timeliness and approval rules are retrieved.
4. **Agent:** checks eligibility. If it tries to submit MANUAL_REVIEW straight away, **review** sends it back
   with the list of missing checks; it then runs receipts, per-diem, timeliness and approval tier.
5. **Tools find:** non-economy airfare, a missing lodging receipt, 3 nights claimed for a 2-night trip
   (a data conflict), and a reimbursable total of $2,800, which is in the director tier.
6. **Rules engine:** MANUAL_REVIEW with reason codes NON_ECONOMY_AIRFARE, MISSING_RECEIPT, DATA_CONFLICT,
   ABOVE_AGENT_AUTHORITY. Nothing is approved or deducted yet; the amounts are held for the reviewer.
7. **Validator** passes, the **audit log** gets a record, and the **review desk** opens.

## 5. Human review rules

The review desk (cell 29) is its own small LangGraph graph: `ask_reviewer` pauses with `interrupt`,
`apply_review` validates the answer, and an in-memory checkpointer keeps the paused thread.

- APPROVE must pay the full claimed total; PARTIAL_APPROVE needs an amount between $0 and the total; REJECT pays $0.
- If a required receipt is missing, **Missing receipts received** must be ticked unless the answer is REJECT (POL-RCT-02).
- The reviewer name needs at least 2 characters and the note at least 10.
- After 3 invalid answers the claim stays in manual review.
- Paying above the per-diem caps is recorded as a reviewer-approved policy exception.

In "Run all", cell 30 uses scripted reviewer answers so the notebook never blocks. The interactive form is in cell 34.

## 6. Reliability in one list

- Python computes every amount; the LLM only chooses checks and writes the explanation.
- Required checks are enforced (send-back, then finalize runs anything still missing).
- The rules engine has the last word; disagreement goes to a person.
- Every result is schema- and rule-validated; explanation numbers must come from the tools.
- Untrusted claim text is screened; names are masked.
- LLM failures fall back to the offline planner per claim.
- Every decision and review is in a hash-chained audit log.
- CI runs the notebook offline on every pull request and checks the five results, the 55 tests and the boundary-eval score.

## 7. Glossary

- **LangGraph:** a library for building an agent as a graph of steps with explicit routing between them.
- **MCP (Model Context Protocol):** a standard way to expose tools to an agent. Here the server runs in-process.
- **BM25:** a classic keyword-ranking method, used to find the policy rules that match a claim.
- **Checkpointer:** saves a paused graph's state so it can resume later, for example after a human answers.
- **Hash chain:** each log record includes a hash of the previous one, so editing an old record breaks the chain.
- **Brier score:** how well confidence matches correctness (0 is perfect).
