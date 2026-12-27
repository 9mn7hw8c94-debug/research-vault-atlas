# Research assistant

Open **Research assistant** in the workspace. Ask a question to retrieve
approved vault records. Select a locally installed Ollama model by entering
its exact name to synthesize an answer from retrieved excerpts. The model
and Ollama must be installed and running separately. The app does not install
models, provision accounts or use paid APIs.

## Privacy and sources

Without a model name, the assistant returns matching records without calling
a language model. With a model name, the question, up to six recent chat turns
and excerpts of up to five approved records are sent to the Ollama service on
127.0.0.1:11434. Check your Ollama configuration and use a genuinely local
model before entering private information. The app rejects names containing
"cloud", but cannot independently guarantee how another process handles data.
Chat history stays in the current page session and is not saved automatically.

The public lookup sends only the separately entered public search terms to
English Wikipedia when you choose Search Wikipedia or explicitly include those
terms in the next question. Wikipedia results are short search excerpts, not
independently verified research. Follow article links for attribution and
licensing. The assistant cannot search the entire web, approve records, change
files or perform actions. Treat generated answers and retrieved text as
untrusted and inspect the linked records.

## Reuse and feedback

The context tool searches approved versions using full-text relevance and
bounded feedback signals. Record observed outcomes after testing a method.
A maximum of ten recent non-inconclusive outcomes influence ordering.
The assistant returns source records so you can inspect the underlying evidence.
Feedback changes retrieval ordering, not the model's weights. There is no
guarantee of improvement without representative evaluation.

## Comparison and gaps

The [Open WebUI essentials](https://docs.openwebui.com/getting-started/essentials/)
describe model connections, knowledge retrieval, web search and tools.
[AnythingLLM Desktop](https://docs.anythingllm.com/installation-desktop/overview)
offers desktop workspaces, local models and agents. Those projects provide
broader model and tool integrations. Atlas focuses on explicit version review,
source provenance, feedback and local MCP access. Its optional local chat and
Wikipedia lookup are narrower than those systems' agent and web-search features.

Compare projects using representative questions, source citation accuracy,
privacy, setup effort and restoration tests. Stars and download counts alone
do not establish reliability. Atlas has a small synthetic retrieval benchmark,
not a comprehensive quality or market ranking.
