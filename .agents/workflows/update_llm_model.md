---
description: How to test and safely update the Gemini LLM model version
---
1. Check the latest available Gemini model via the Google Cloud/MakerSuite API and verify its exact model string (e.g., `gemini-3.1-pro-preview`).
2. Update the model configuration string in `config.py` or `llm_service.py` with the new version.
3. Run a standalone test script to verify the new model respects the expected prompt structure and output format.
4. Run the backend AI evaluation test suite to ensure the new model does not regress on parsing logic, particularly checking edge cases like the `ROG` versus `ROP` ticker symbol confusion.
