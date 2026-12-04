# ActionPilot V2 — AI Agent
CS4680 Prompt Engineering | AI Agent Project

ActionPilot V2 helps students and busy users automate routine tasks across a SQLite task database, a private file workspace, arithmetic and the Open-Meteo weather API. It extends the original ActionPilot assistant with multi-action plans and an explicit execution review.

## Run locally
Python 3.10+ recommended. From this directory:
```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Create `.streamlit/secrets.toml` with `OPENAI_API_KEY = "your-real-key"`, or set `OPENAI_API_KEY` in your environment. Never commit this file. The key is server-side only. An active API account with available credits is required.

## Deploy
1. Create a new GitHub repository named `ActionPilot-V2` and upload the contents of this folder (app.py must be at the repository root).
2. At https://share.streamlit.io/ create a new app from that repository, branch main, entry point app.py. Request the subdomain `actionpilot-v2` if available.
3. In Advanced settings → Secrets, set `OPENAI_API_KEY = "your-real-key"` to enable planning. Never commit the key. A public app with a shared key can incur charges; use a limited project key and monitor usage.
4. Open the deployed app and run the demo prompts. Submit the actual GitHub, deployed app and video links through the course Google Form: https://forms.gle/nMHp5owwYidszwt58

## Architecture
Natural language → OpenAI JSON plan → strict allowlist and argument validation → user review → sequential execution → status and SQLite audit log. The model cannot execute arbitrary shell commands or Python. The calculator interprets a restricted arithmetic syntax tree. File paths are restricted, existing files cannot be overwritten, and deletions require explicit confirmation. The OpenAI SDK retries transient failures up to twice; API errors are displayed without exposing credentials. Weather uses a fixed HTTPS endpoint with a timeout.

## Examples
- Create a high priority task called Study, save a note called review with content Exam Friday, and calculate 25*4.
- Show my tasks and list my files.
- Get current weather at latitude 34.05 and longitude -118.24.
- Delete review.md (review the plan and explicitly authorize deletion).

## Tests and limitations
Run `python -m pytest -q`. Six automated tests cover tasks, file safety, validation, arithmetic, multi-action plan parsing and mocked weather. Live OpenAI and weather requests require network access; they were not tested in the build environment. Plans contain up to five independent actions; no dynamic references to previous results. Execution stops on the first failure; earlier successful actions are not rolled back. Each browser session has temporary isolated storage; data may disappear when the session ends or server restarts. Logs are local to that session. Weather is informational, not a safety-critical forecast.

## V2 personal workspace
A single-column, calm workspace with a botanical mark, editorial heading, guided request composer, sequential plan review and activity. Workspace counts are shown in the workspace tab rather than dominating the home page.
