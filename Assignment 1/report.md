# Assignment 1 — Detecting Scientific Conflicts with Prompting
**Engineering with Generative AI · Winter Semester 2026/27**  
**Student:** Arnav Gurucharan Hoskote · **Student ID:** 434347  |  **Run date:** 6 December 2026  |  **Model:** Qwen3:4b via Ollama

## 1. Paper-pair selection
The three pairs were selected through searches of arXiv and conference proceedings for papers that revisit a shared question using a different measurement or evaluation setup. Search terms covered emergent abilities and scaling metrics, false-belief/ Theory-of-Mind evaluation, and LLM self-refinement/self-correction. The six full texts are openly available.

1. **Emergent abilities — methodological disagreement.** Wei et al. (2022), *Emergent Abilities of Large Language Models*, define an emergent ability as one absent in smaller models but present in larger ones. Schaeffer et al. (2023), *Are Emergent Abilities of Large Language Models a Mirage?*, argue that discontinuous metrics can make smooth performance improvements appear sudden. The pair tests whether the claimed emergence is a capability change or partly a measurement effect [1, 2].
2. **Theory of Mind — methodological disagreement.** Kosinski (2023, arXiv v1), *Theory of Mind May Have Spontaneously Emerged in Large Language Models*, reports 70% and 93% success on false-belief tasks for GPT-3 davinci-002 and davinci-003. Ullman (2023, arXiv v1), *Large Language Models Fail on Trivial Alterations to Theory-of-Mind Tasks*, shows that small changes preserving the task's ToM principle can reverse outcomes. The disagreement concerns how much success on canonical vignettes establishes robust belief attribution [3, 4].
3. **Self-refinement — definition/scope mismatch.** Madaan et al. (2023), *Self-Refine: Iterative Refinement with Self-Feedback*, report gains across seven varied tasks using a same-model generate-feedback-revise loop. Huang et al. (2024), *Large Language Models Cannot Self-Correct Reasoning Yet*, focus on intrinsic self-correction for reasoning without external feedback and report that it can fail or reduce performance. The task scope and operational definitions differ, so this is not a direct contradiction [5, 6].

## 2. Prompts and setup
The same abstract text for each pair was supplied to both prompts. Six sequential calls were run locally using Qwen3:4b through Ollama, with temperature 0, JSON response mode, and a requested 2–4 sentence explanation.

**Prompt 1 — zero-shot:**
> You are analyzing two scientific papers for a research-methods assignment. Identify the substantive disagreement, if any. Do not assume that different scopes are direct contradictions. Return ONLY valid JSON with exactly these keys: conflicting_claim (string), conflict_type (one of: contradictory_results, methodological_disagreement, replication_failure, definition_scope_mismatch, effect_size_disagreement, outdated_information), explanation (2-4 sentences). If the evidence is insufficient, state the uncertainty in the explanation.
>
> PAPER A
> Title: {title_a}
> Abstract: {abstract_a}
>
> PAPER B
> Title: {title_b}
> Abstract: {abstract_b}

**Prompt 2 — structured comparison:**
> Act as a careful scientific reviewer. Compare the two papers in stages: (1) state the shared research question; (2) extract Paper A's central finding and Paper B's central finding; (3) decide whether the difference is a direct contradiction or instead arises from methods, definitions, populations, tasks, metrics, or scope; (4) select the single best conflict category. Do not infer details not present in the supplied text. Return ONLY valid JSON with exactly: conflicting_claim (string), conflict_type (one of: contradictory_results, methodological_disagreement, replication_failure, definition_scope_mismatch, effect_size_disagreement, outdated_information), explanation (2-4 sentences).
>
> PAPER A
> Title: {title_a}
> Abstract: {abstract_a}
>
> PAPER B
> Title: {title_b}
> Abstract: {abstract_b}

## 3. Results and evaluation
The predicted category was compared automatically with the gold-label category. Claim correctness and explanation quality were assessed against the reference answers; explanation quality uses the requested 1–5 scale.

| Pair | Strategy | Predicted type | Type correct | Claim correct | Explanation / 5 |
|---|---|---|---|---|---:|
| 1 — Emergent abilities | Zero-shot | Definition/scope | No | Yes | 4 |
| 1 — Emergent abilities | Structured | Definition/scope | No | Yes | 3 |
| 2 — Theory of Mind | Zero-shot | Methodological | Yes | Yes | 4 |
| 2 — Theory of Mind | Structured | Definition/scope | No | Yes | 4 |
| 3 — Self-refinement | Zero-shot | Methodological | No | Yes | 2 |
| 3 — Self-refinement | Structured | Definition/scope | Yes | No | 2 |

The model selected the gold conflict category in **2/6 runs (33.3%)**. The main claim was judged correct in **5/6 runs**, and the mean explanation score was **3.2/5**. The structured prompt was not consistently better: it returned the correct category for Pair 3 but not Pairs 1 or 2.

## 4. Error analysis
A clear error appears in Pair 3. The zero-shot answer states the correct average improvement of about 20% in `conflicting_claim`, but its explanation changes this to 2.0%, a tenfold discrepancy. The structured answer writes “2:0%” and describes Paper A's feedback as external, although Self-Refine uses the same LLM as generator, feedback provider and refiner. These errors suggest that the model did not keep the numerical result consistent across fields and did not carefully distinguish model-generated feedback from external feedback. A further pattern is category confusion: the model often labels measurement or task-design differences as definition/scope mismatches even where the gold label treats them as methodological disagreements.

## 5. Can a conflict be identified from abstracts alone?
Abstracts were enough to suggest the broad tension in each pair, but not enough for reliable classification or detailed evidence. Pair 1 requires checking which metrics make performance look discontinuous. Pair 2 requires inspecting the specific false-belief vignette variations and their outcomes. Pair 3 requires comparing the Self-Refine feedback loop with the reasoning-focused intrinsic self-correction setup. Those details are explained more fully in methods, results, figures and tables. Abstract-only prompting is useful for proposing a candidate conflict; Assignment 2's RAG stage should retrieve full-text evidence to test whether the findings are genuinely comparable.

## AI-use acknowledgement
ChatGPT was used to refine literature-search terms, compare candidate paper pairs, help prepare and check draft gold-label records, formulate the two prompt strategies, develop and debug the Python script, and edit this report. I ran all six experiments locally using Ollama and Qwen3:4b. ChatGPT also provided a second-pass assessment of claim correctness and explanation scores against the gold labels; those judgements are documented in `outputs/evaluation_results.csv` and should be checked by me before submission. The LLM responses were treated as experimental outputs rather than as authoritative interpretations of the papers.

## References
[1] Wei, J. et al. (2022). *Emergent Abilities of Large Language Models*. https://arxiv.org/abs/2206.07682  
[2] Schaeffer, R., Miranda, B. & Koyejo, S. (2023). *Are Emergent Abilities of Large Language Models a Mirage?* NeurIPS 2023. https://arxiv.org/abs/2304.15004  
[3] Kosinski, M. (2023). *Theory of Mind May Have Spontaneously Emerged in Large Language Models*. arXiv:2302.02083v1. https://arxiv.org/abs/2302.02083v1  
[4] Ullman, T. (2023). *Large Language Models Fail on Trivial Alterations to Theory-of-Mind Tasks*. arXiv:2302.08399v1. https://arxiv.org/abs/2302.08399v1  
[5] Madaan, A. et al. (2023). *Self-Refine: Iterative Refinement with Self-Feedback*. NeurIPS 2023. https://arxiv.org/abs/2303.17651  
[6] Huang, J. et al. (2024). *Large Language Models Cannot Self-Correct Reasoning Yet*. ICLR 2024. https://arxiv.org/abs/2310.01798
