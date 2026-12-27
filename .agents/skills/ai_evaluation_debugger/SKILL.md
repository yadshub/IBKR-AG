---
name: AI Evaluation Debugger
description: Safely test and debug LLM prompt generation for the AI portfolio evaluation module to prevent asset misidentifications like ROG vs ROP.
---

## Purpose
This skill provides instructions on how to isolate the payload sent to the Gemini LLM and verify that ticker symbols and asset descriptions are being correctly mapped.

## Instructions for AI Agent
When asked to debug an AI misidentification or tweak the prompt:
1. Open up the files handling the API integration calls.
2. Review the data payload constructed for the LLM. Ensure `company_description` or full `asset_name` is explicitly included alongside the `ticker_symbol`.
3. Identify the isolated prompt string.
4. If necessary, write a quick scratchpad script in `/tmp/test_prompt.py` to call the LLM with the new payload format.
5. Validate that the LLM responds without hallucinating or mixing up companies (e.g. Roche Holding `ROG` versus Roper Technologies `ROP`).

## Common Pitfalls
- Only passing the ticker symbol to the LLM. You **must** pass the full name, e.g., `"Symbol": "ROG", "Name": "Roche Holding AG"`.
- Failing to parse the JSON response correctly if the LLM adds markdown backticks (```json). Always use regex or stripping methods to extract pure JSON.
