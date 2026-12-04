# ActionPilot V2 — 1–2 minute demo

**0:00–0:20** — Show the app. “This is ActionPilot V2, my CS4680 AI Agent project. It solves the problem of switching between tools for everyday tasks. Unlike a chatbot, it turns natural language into executable operations.”

**0:20–0:55** — Enter: `Create a high priority task called Study, save a note called review with content Exam Friday, and calculate 25*4.` Show the numbered action cards and expand Raw JSON plan, click Execute plan, then show the calculation in Your recent activity and the task and file in Your workspace. “The OpenAI model creates a structured JSON plan. My Python executor validates each action and runs it in order.”

**0:55–1:15** — Enter: `Get current weather at latitude 34.05 and longitude -118.24.` Approve and show the result if available. “The agent can also call an external weather API.”

**1:15–1:40** — Enter: `Delete review.md.` Show the confirmation checkbox, approve and execute. Show the Activity tab. “Destructive actions require explicit permission. Every attempted execution is logged, and failures stop the remaining plan.”

**1:40–1:50** — “ActionPilot V2 demonstrates prompt engineering, structured output, multi-domain execution and safety in a working Streamlit application.”

Record only after testing. Hide API keys and use a fresh session for the demo.
