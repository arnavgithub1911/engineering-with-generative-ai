# Assignment 1 — Detecting Scientific Conflicts with Prompting

**Student:** Arnav Gurucharan Hoskote  
**Student ID:** 434347  
**Model:** Qwen3:4b through Ollama (local execution)

## Project contents

- `data/paper_pairs.json`: bibliographic details, open-PDF links and the abstract text supplied to the model.
- `gold_labels/`: one reference answer per pair, including the disputed claim, conflict category, evidence and explanation.
- `src/run_experiments.py`: executes two prompting strategies on the three pairs.
- `outputs/pair*_*.json`: six model responses from the corrected run on 6 December 2026.
- `outputs/evaluation_template.csv`: blank template created for a future run.
- `outputs/evaluation_results.csv`: completed manual assessment for the run included in this package.
- `report.md`, `report.docx`, `report.pdf`: report source and two-page report.

## Reproduce the experiments (free local execution)

1. Install Ollama for Windows: https://ollama.com/download/windows
2. Download the model once: `ollama run qwen3:4b`. When the chat opens, enter `/bye`; keep the Ollama application running.
3. Open PowerShell in this project folder and install dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

4. Execute all six experiments:

```powershell
python -u src/run_experiments.py --provider ollama --model qwen3:4b
```

The same abstract text is passed to both strategies for each pair. The script runs the calls sequentially, uses temperature 0 and JSON response mode, and saves each response in `outputs/`. No OpenAI API key, paid credits or subscription is required.

## Evaluation

`outputs/evaluation_results.csv` records the review for the six outputs in this package. `type_correct` is computed by comparing the predicted category with the gold-label category. `claim_correct_manual` and `explanation_score_1_to_5` are manual assessment fields. The explanation score follows the assignment scale: 1 = wrong, 5 = as good as the reference explanation. Review the notes and confirm the judgements before submission.

The script creates a fresh `evaluation_template.csv` on every run. It does not overwrite the separate `evaluation_results.csv` file.

## Gold labels and paper access

The gold-label files are reference judgements and should be checked against the cited sections and tables in the full papers. Open-access PDF URLs are recorded in `data/paper_pairs.json`; the PDFs are not duplicated in this repository. For Pair 2, the selected source is explicitly Kosinski's arXiv v1, which reports 70% for davinci-002 and 93% for davinci-003.

## AI-use statement

ChatGPT assisted with refining search terms, comparing candidate pairs, preparing draft gold-label records, formulating prompts, developing/debugging the Python script, second-pass evaluation support, and editing the report. The six experiments themselves were run locally using Ollama and Qwen3:4b. The model outputs are retained as experimental results, not presented as authoritative interpretations of the papers.

## Troubleshooting

Check the local model and server with:

```powershell
ollama list
Invoke-RestMethod http://localhost:11434/api/tags
```

If needed, open Ollama from the Windows Start menu or run `ollama serve` in a separate terminal.
