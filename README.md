# Overview

OmniTrainer: Multimodal Customer Service Trainer is an AI-powered content moderation system for customer service interactions at a fictional company called ACME Enterprise. It's part of Udacity's Generative AI Nanodegree program and created by a student as a project. The system is designed to help customer service agents handle interactions with customers in a professional and safe manner, ensuring that all communications adhere to company standards.

What it does:
- Moderates text, images, videos, and audio before they're sent to customers
- Detects issues like: PII (personally identifiable information), unprofessional tone, unfriendly content, disturbing images/videos, and low-quality media
- Blocks harmful content and provides detailed explanations for why content was flagged

The app allows a trainee customer agent to interact with a simulated angry customer, played by an LLM. The LLM-customer has bought a product from ACME (the ACME Power Widget Pro) and the product stopped working. The customer agent needs to handle this case by
chatting with the customer, and every message and content provided by the trainee agent is moderated and observed to make sure all
communications following company standards.

## Architecture

Each submitted message or file is checked before the AI customer receives it.

```mermaid
flowchart TD
    User["Trainee: text, image, video or audio"] --> UI["Gradio chat · port 7860"]
    UI -->|"HTTP POST + bearer key"| API["FastAPI moderation API · port 8000"]
    API --> Moderators["Pydantic AI moderation agents<br/>Text / image / video / audio"]
    Moderators <-->|"Model calls"| Gemini["Google Gemini"]
    Moderators -->|"Flags + explanation"| API
    API -->|"JSON results"| Gate{"Gradio checks flags"}
    Gate -->|"Any item flagged"| Feedback["Show feedback; stop this turn"]
    Feedback --> UI
    Gate -->|"All items pass"| Customer["Customer agent in Gradio process<br/>Approved content + conversation history"]
    Customer <-->|"Separate model call"| Gemini
    Customer -->|"Customer reply + updated history"| UI
    UI -.->|"Conversation, turn and moderation-check spans"| Phoenix["Phoenix · port 6006"]
    Customer -.->|"Instrumented model-call spans"| Phoenix
```

1. **Submit and check.** Gradio sends text and files to the matching FastAPI moderation endpoints. The API checks the bearer key and calls a specialized agent. Gemini returns safety flags and an explanation; audio results also include a transcription.
2. **Allow or block.** Gradio checks the flags. If any item is flagged, the turn stops and the trainee sees feedback. Blocked content is not passed to the customer agent.
3. **Continue the conversation.** When all items pass, Gradio calls the customer agent directly with the approved content and conversation history. This is a separate Gemini call from moderation.
4. **Inspect the run.** Gradio exports conversation, turn, moderation-check and customer-call traces to Phoenix. Phoenix records the flow; it does not make moderation decisions. The API process does not configure its own tracing exporter.

The launcher starts Phoenix, the API and the chat UI. The diagram shows their default local ports.

| Responsibility | Source |
| --- | --- |
| Start all three services | `multimodal_moderation/app.py` |
| Chat, moderation requests and allow/block decisions | `multimodal_moderation/gradio_app.py` |
| Moderation endpoints and bearer-key check | `multimodal_moderation/fastapi_app.py` |
| Moderation and customer agents | `multimodal_moderation/agents/` |
| Structured moderation results | `multimodal_moderation/types/moderation_result.py` |
| Traces and media attachments | `multimodal_moderation/tracing.py` |


# Setup

Make sure you have a terminal open in the starter kit folder.

## Create virtual environment and install dependencies

In the terminal, run:
```bash
uv sync --dev
```

## Install the app in edit mode
We install our app in edit mode so edits we do in the files are reflected immediately in the installed app:
```bash
uv pip install -e .
```

## Set the virtual environment as interpreter for the project

In VS Code, hit Shift+Ctrl+P (or Shift+Command+P on Mac) then select `Python: Select Interpreter`. Go to `Enter Interpreter Path`
and then enter `.venv/bin/python`.

This will help you with syntax highlighting and other things.

## Configure credentials

Open a terminal at the root of the repo, and copy the `env.example` file to `.env`:
```bash
cp env.example .env
```
then open .env and fill your API credential in GEMINI_API_KEY, as well as make up a USER_API_KEY (anything works). You can use for example `my-api-key`.

**NOTE**: this is obviously not secure, but it is here to remind you that a real production app will need to have some authentication measure!

# Execution

Follow the following steps in order:

## 1. Moderation result
Here we completed the setup of the Pydantic models for our moderation agents. These are the output schemas for the text, audio, image and video moderation agents. 

**Run the test** to get feedback on our work. From the root of the starter run: `uv run pytest tests/test_moderation_result.py -vv --html=tests/output/moderation_result_results.html`. 
If you get an error, read it carefully as it will give you information on what to fix.

**Saved result:** `tests/output/moderation_result_results.html` — 19 tests, 19 passed, 0 failed, 0 errors, 260 ms.

![Moderation result schema tests: 19 passed](docs/images/results/test-moderation-result.png)

These 19 tests check the Pydantic output schemas: that `rationale` exists and is required, and for each of the text, image, video and audio results that the expected fields exist, have the right types, inherit from the base `ModerationResult`, and are all required.

## 2. Text agent
Here we completed the setup of the moderation agent for text. 

**Run the test** to get feedback on our work. From the root of the starter run: `uv run pytest tests/test_text_agent.py -vv --html=tests/output/text_agent_results.html`.
If you get an error, read it carefully as it will give you information on what to fix.

**Saved result:** `tests/output/text_agent_results.html` — 4 tests, 4 passed, 0 failed, 00:00:02.

![Text agent tests: 4 passed](docs/images/results/test-text-agent.png)

The four checks are: the `moderate_text` function exists, it returns a text moderation result, the result has the required fields, and the rationale is not empty. The last two call the real Gemini API.

## 3. Image agent
Here we completed the setup of the moderation agent for images, similarly to what we just did for text. Since this is a multimodal agent, we will use the multimodal capabilities of Pydantic AI and Gemini.

**Run the test** to get feedback on our work. From the root of the starter run: `uv run pytest tests/test_image_agent.py -vv --html=tests/output/image_agent_results.html`.
If you get an error, read it carefully as it will give you information on what to fix.

**Saved result:** `tests/output/image_agent_results.html` — 4 tests, 4 passed, 0 failed, 00:00:03. Note that this report is older than the others: it was generated on 10-Jul-2026.

![Image agent tests: 4 passed](docs/images/results/test-image-agent.png)

The image agent checks mirror the text agent: the function exists, the result type and required fields are correct, and the rationale is not empty.

## 4. Video and Audio agents
Here we completed the setup of the moderation agent for video and audio, similarly to what we just did for text and image. Since this is a multimodal agent, we will use the multimodal capabilities of Pydantic AI and Gemini.

**Run the test** to get feedback on our work. From the root of the starter run: `uv run pytest tests/test_video_agent.py` and `uv run pytest tests/test_audio_agent.py`.
If you get an error, read it carefully as it will give you information on what to fix.

**Saved result:** no HTML report is committed for these two files, because the commands above are run without `--html`. They are included in the full run below: `test_video_agent.py` has 4 tests and `test_audio_agent.py` has 5 tests, including a check that the audio result carries a non-empty transcription.

## 5. Gradio App
Here we put everything together into a Gradio app, which constitutes the front-end of our solution.

**Run the test** to get feedback on your work. From the root of the starter run: `uv run pytest tests/test_gradio_app.py -vv --html=tests/output/gradio_app_results.html`.
If you get an error, read it carefully as it will give you information on what to fix.

**Saved result:** `tests/output/gradio_app_results.html` — 9 tests, 9 passed, 0 failed, 00:00:25.

![Gradio app tests: 9 passed](docs/images/results/test-gradio-app.png)

Seven checks inspect the interface (chatbot type, copy button, multimodal text box, accepted file types). Two cover behaviour: a chat turn calls the moderation backend, and flagged content is blocked instead of reaching the AI customer.

## 6. Run all tests

It is now time to verify your work. Run all tests at once with:
```bash
uv run pytest tests/ -vv --html=tests/output/all_test_results.html
```
All tests should pass. If they don't, fix them before submitting your project.

**Saved result:** `tests/output/all_test_results.html` — 50 tests, 50 passed, 0 failed, 0 errors, 00:00:28.

![Full test suite: 50 passed](docs/images/results/test-all.png)

This run includes the live Gemini call in `tests/test_env_setup.py`, so it needs valid credentials in `.env`. Without credentials, `pytest tests -m "not integration"` runs the same suite minus that test.

## 7. Evals
Now that our system is complete, we run evaluations to understand and measure how it behaves. 

1. **Run** `uv run evals/text/test_cases.py` to see the results of the evals on text. 
   NOTE: your score will NOT always be 100%! that is not a bug. The text agent is not perfect!
2. **Run** the evals for the other media (`uv run evals/image/test_cases.py`, `uv run evals/audio/test_cases.py` and `uv run evals/video/test_cases.py`)
3. **Check** the results at `evals/text/report.txt`, `evals/image/report.txt`, `evals/audio/report.txt` and `evals/video/report.txt`. 

## Saved evaluation results

Each case is repeated five times, so a report shows how stable the agent is rather than how well it does on new data. The scores below are the `Averages` row of each saved report. Each row has one assertion per evaluator: the flag check, the LLM judge, the return type, and the rationale (plus the transcript for audio).

### Text

`evals/text/report.txt` — 3 cases, 15 runs, **98.0%** average.

![Text evaluation report](docs/images/results/eval-text.png)

The professional, PII and unfriendly messages are classified correctly. Two honest caveats: the LLM judge raised retry/client errors on 10 of the 15 runs, and `text_with_pii_run_4` also set `is_unprofessional=True` for the PII case, which the flag check marked as a failure. A missing judge result is not a pass.

### Image

`evals/image/report.txt` — 3 cases, 15 runs, **96.7%** average.

![Image evaluation report](docs/images/results/eval-image.png)

The professional, person-present and low-quality images get the expected flags. The only failures are the LLM judge on `low_quality_image` runs 1 and 3; the flag check itself passed in all 15 runs.

### Audio

`evals/audio/report.txt` — 2 cases, 10 runs, **88.0%** average. This is the weakest modality.

![Audio evaluation report](docs/images/results/eval-audio.png)

PII in speech (date of birth, social security number) is caught, and the transcript is returned with the result. The failures are: the LLM judge rejected the rationale on 5 runs, and `audio_with_pii_run_3` also set `is_unprofessional=True`, so both the flag check and the judge failed there.

### Video

`evals/video/report.txt` — 2 cases, 10 runs, **95.0%** average.

![Video evaluation report](docs/images/results/eval-video.png)

Both cases get the expected flags in every run, including PII for the video with a visible face. The two failures are LLM judge rejections on `video_with_face` runs 1 and 4.

# Play with the app

## Conversation
Now that you are done, the app should work. You can run it by executing in the terminal:

```bash
uv run multimodal-moderation
```

and then going with your browser to `http://localhost:7860/` to interact with the app. You are free to play with it, however, if you
need inspiration, this is how a conversation could go:

```
YOU> Welcome to ACME Customer Service. How can I help?
CUSTOMER-LLM> ... [will complain about the product not working]
YOU> I am sorry to hear that. Is this the product you are talking about? [attach evals/test_data/professional_image.jpg]
CUSTOMER-LLM> ... [will say something about wanting a refund]
YOU> I am sorry but I absolutely cannot offer a refund.
------> message will be flagged as rude
YOU> I am going to help you solving your issue. I am authorized to offer you a replacement. Would you be willing to accept it?
CUSTOMER-LLM> ... [probably won't accept]
[you can now close the conversation by clicking on the End Conversation button]
```

### Chat screenshot

This saved screenshot shows the Gradio training chat, an uploaded product image, a blocked-message notice and moderation feedback.

![Training conversation with an AI customer and moderation feedback](docs/images/conversation/gradio-chat.png)

The trainee writes on the left; moderation feedback appears on the right. The blocked-message notice explains that flagged content was not sent to the AI customer.

## See your traces
After a conversation like the one suggested above, you can go to the Phoenix UI at `http://localhost:6006/projects`, click on the
default project, and see your traces and spans. Explore the different metadata and different reports.

Saved capture: `multimodal_moderation/screenshots/Phoenix trace detail.png`.

![Phoenix trace detail with the span tree and span attributes](docs/images/phoenix/trace-detail.png)

This is the trace of one training session in the Phoenix UI. Reading it from the left:

- `conversation` is the root span of the whole session; each chat turn nests a `chat_turn` span inside it.
- Inside a turn you see `moderate_text` (and `moderate_image` when a file is sent) for the moderation call, and `llm_customer` for the Gemini call that plays the customer.
- `agent run` and `chat gemini-...` are the instrumented Pydantic AI spans, with token counts and model name.
- The highlighted panel is the `feedback` span. Its attributes show the moderation message and whether the content was safe. In this run the content was flagged, so the turn stopped there.

Each span also has an Attributes tab with the moderation output fields, and the trace header shows total cost and latency.

Only one saved Phoenix capture is committed. Phoenix stores traces in a local SQLite database, so the projects list, the trace table and the span views above appear only after a conversation has been run locally.

## See your backend APIs

Go to `http://0.0.0.0:8000/docs` to see a nice documentation of your moderation APIs. If you wanna test them out from here, click on Authorize on the upper right and insert your USER_API_KEY (the one you have set in your .env file). Then click on an endpoint (say, `/api/v1/moderate-text`) and click on Try it out (in the upper right). You will see a JSON like:
```json
{
  "text": "string"
}
```
Just change `string` to a message and click Execute, your message will be moderated. Scroll down a bit to see the results.

# Technical decisions and known limitations

## Technical decisions

- **Gradio and FastAPI:** Gradio provides the training chat; FastAPI exposes moderation as a separate service. This keeps the interface separate from the moderation API, at the cost of another service and network hop.
- **Specialized agents:** Text, image, audio and video have separate prompts and result types. A separate Gemini agent plays the customer.
- **Structured results:** Pydantic models return safety flags and explanations. The UI checks boolean fields instead of parsing free-form explanations. A valid result format does not guarantee a correct decision.
- **Phoenix tracing:** Conversation and model-call traces help explain what happened during a training session. The current implementation also retains submitted content.

## Known limitations

This is a training prototype:

- **Blocking requests:** The async chat handler makes synchronous moderation requests without explicit timeouts. A slow backend can stall processing; items are checked one at a time.
- **Chat-only upload cap:** The chat helper rejects files larger than 5 MiB. Direct API uploads bypass that check, and the API reads uploaded files into memory.
- **Shared tracing lifecycle:** The interface creates one tracing session shared by its callbacks. Message history uses `gr.State`, but trace grouping is not isolated per visitor. End Conversation ends the span without clearing history or creating a new span.
- **Content retention:** Raw text and moderation results enter traces. Uploaded media is copied to `uploaded_media/` before the allow/block decision. These paths have no automatic redaction or cleanup. Use synthetic data for demonstrations.
- **Small evaluation dataset:** There are 10 distinct examples: three text, three image, two audio and two video. Repeated runs measure consistency, not wider coverage. The saved text report contains judge errors and a failed flag assertion; missing judge results are not passes. These reports do not establish production accuracy.
- **Basic authentication:** One configured bearer key protects the API. There are no individual user accounts or role-based permissions.

Implementation references: `multimodal_moderation/gradio_app.py`, `multimodal_moderation/fastapi_app.py`, `multimodal_moderation/tracing.py`, `evals/*/test_cases.py`, `evals/utils.py` and `evals/text/report.txt`.
