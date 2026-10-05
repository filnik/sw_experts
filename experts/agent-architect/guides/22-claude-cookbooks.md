# Anthropic Claude Cookbooks - Practical Guide

**Reviewed:** 2026-10-05. The [Claude Cookbooks repository](https://github.com/anthropics/claude-cookbooks) is a collection of examples, not the normative reference for current API parameters. Check the linked [Claude API documentation](https://platform.claude.com/docs/en/api/overview) before copying an older notebook.

## 1. Overview

### What the Repository Is

The [Claude Cookbooks repository](https://github.com/anthropics/claude-cookbooks) is Anthropic's collection of practical recipes, patterns, and reference implementations for building applications with Claude. The repository's former `anthropic-cookbook` URL redirects to `claude-cookbooks`. Use a notebook to learn a pattern, then verify model IDs, tool versions, and API options against current documentation.

Many recipes are executable Jupyter notebooks; the repository also contains Markdown, code, and sample assets. They are examples that need environment setup and may use older API versions. The useful approach is to start with a concrete problem, run the example, and adapt and test it for the target environment.

### Repository Structure

The following is an illustrative map of the repository areas covered by this guide; check the live repository tree for exact notebook paths:

```
claude-cookbooks/
├── capabilities/             # Classification, RAG, Summarization
│   ├── classification/
│   ├── retrieval_augmented_generation/
│   └── summarization/
├── tool_use/                 # Tool calling, agent loops, compaction
│   ├── calculator_tool.ipynb
│   ├── customer_service_agent.ipynb
│   ├── tool_use_with_pydantic.ipynb
│   ├── tool_choice.ipynb
│   ├── parallel_tools.ipynb
│   ├── automatic-context-compaction.ipynb
│   ├── memory_cookbook.ipynb
│   ├── extracting_structured_json.ipynb
│   ├── tool_search_with_embeddings.ipynb
│   ├── vision_with_tools.ipynb
│   └── programmatic_tool_calling_ptc.ipynb
├── patterns/agents/          # Architectural patterns for agents
│   ├── basic_workflows.ipynb
│   ├── evaluator_optimizer.ipynb
│   ├── orchestrator_workers.ipynb
│   └── prompts/
├── skills/                   # Modular skills (Excel, PDF, Word, PPT)
│   ├── notebooks/
│   ├── custom_skills/
│   └── sample_data/
├── extended_thinking/        # Extended reasoning
├── multimodal/               # Vision, images, charts
├── third_party/              # Integrations (Pinecone, Voyage AI, Wikipedia)
├── misc/                     # Prompt caching, older JSON recipes, moderation
├── coding/                   # Code generation and analysis
├── finetuning/               # Model fine-tuning
├── observability/            # Monitoring and logging
└── tool_evaluation/          # Tool effectiveness evaluation
```

### How to Use It

**Prerequisites depend on the recipe.** API examples generally need an Anthropic API key and the dependencies specified by that notebook. Verify the notebook's Python and SDK requirements before running it.

**Recommended approach:**
1. Start with the [Claude API Fundamentals](https://github.com/anthropics/courses/tree/master/anthropic_api_fundamentals) course if you are new to the APIs
2. Identify the thematic directory pertinent to your use case
3. Open the corresponding notebook and run it cell by cell
4. Adapt the code to your context, replacing example data with real data

---

## 2. Tool Use Patterns

### Defining Tools

The heart of tool use in Claude is the definition schema. Each tool is described as a JSON dictionary with three fundamental fields: `name`, `description`, and `input_schema`. The input schema follows the JSON Schema format, with support for types, constraints, descriptions, and required fields.

```python
tools = [
    {
        "name": "get_customer_info",
        "description": "Retrieves customer information by ID. "
                       "Returns name, email, and phone.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Unique identifier of the customer."
                }
            },
            "required": ["customer_id"]
        }
    },
    {
        "name": "get_order_details",
        "description": "Retrieves the details of a specific order.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Unique identifier of the order."
                }
            },
            "required": ["order_id"]
        }
    },
    {
        "name": "cancel_order",
        "description": "Cancels an order. Returns confirmation of the cancellation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "ID of the order to cancel."
                }
            },
            "required": ["order_id"]
        }
    }
]
```

### The Agent Loop

The fundamental pattern for Claude agents is the tool-use cycle. The model may request multiple tools in one response. Append the whole assistant response, execute and return a result for **each** `tool_use` block, then continue with the accumulated conversation until the stop reason is no longer `tool_use`. Validate inputs and authorize side effects in application code. See the [current tool-call guide](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) for the message contract.

```python
def agent_loop(user_message, model):
    messages = [{"role": "user", "content": user_message}]

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        tools=tools,
        messages=messages
    )

    # Loop while Claude requests tools
    while response.stop_reason == "tool_use":
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use":
                try:
                    result = process_tool_call(block.name, block.input)
                    results.append({
                        "type": "tool_result", "tool_use_id": block.id,
                        "content": str(result),
                    })
                except Exception as exc:
                    # Log details privately; do not leak secrets in model-visible errors.
                    results.append({
                        "type": "tool_result", "tool_use_id": block.id,
                        "content": f"Tool failed: {type(exc).__name__}",
                        "is_error": True,
                    })
        messages.append({"role": "user", "content": results})

        response = client.messages.create(
            model=model,
            max_tokens=4096,
            tools=tools,
            messages=messages
        )

    # Inspect stop_reason (including refusal or max_tokens) in real applications.
    return "\n".join(block.text for block in response.content if block.type == "text")
```

### Tool Selection Control with tool_choice

The `tool_choice` parameter allows control over selection behavior:

- **`auto`** (default): Claude autonomously decides whether and which tool to invoke. Ideal when you want the model to evaluate whether a tool is necessary based on context.

- **`tool`** with a specific name: requires that tool for the turn. Use it when the request must go through a particular tool; use [structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) when the requirement is a validated JSON response.

- **`any`**: requires Claude to use at least one tool, but leaves the choice of which one. Suitable for scenarios like SMS chatbots where every interaction must pass through a communication tool.

```python
# Force the use of a specific tool
response = client.messages.create(
    model=model,
    max_tokens=1024,
    tools=tools,
    tool_choice={"type": "tool", "name": "print_sentiment_scores"},
    messages=messages
)
```

### Validation with Pydantic

The cookbook shows how to use Pydantic models to validate tool inputs before execution, adding a critical layer of safety for production applications:

```python
from pydantic import BaseModel, EmailStr, Field

class Author(BaseModel):
    name: str
    email: EmailStr

class Note(BaseModel):
    note: str
    author: Author
    tags: list[str] | None = None
    priority: int = Field(ge=1, le=5, default=3)
    is_public: bool = False

def process_tool_call(tool_name, tool_input):
    if tool_name == "save_note":
        # Pydantic validation raises exceptions if data is not valid
        note = Note(
            note=tool_input["note"],
            author=Author(
                name=tool_input["author"]["name"],
                email=tool_input["author"]["email"]
            ),
            priority=tool_input.get("priority", 3),
            is_public=tool_input.get("is_public", False)
        )
        return save_note(note)
```

### Best Practices for Tool Use

1. **Detailed descriptions**: tool descriptions are the primary factor that drives Claude's selection. They must be precise, with examples of when to use and when not to use the tool.
2. **Useful schemas**: mark genuinely required fields and add descriptions and constraints where they clarify or validate the input. Client-side validation still governs execution.
3. **Clear use conditions**: state when a tool is needed and when it is not; avoid adding long generic system instructions to compensate for vague tool descriptions.
4. **Client-side validation**: use Pydantic or schema validation to verify inputs before executing the tool.
5. **Graceful error handling**: return clear error messages as `tool_result` instead of crashing the loop.

---

## 3. Agent Skills

### The Modular Skill System

The [cookbook skills examples](https://github.com/anthropics/claude-cookbooks/tree/main/skills) demonstrate document-generation skills and custom development. The portable format is specified by [Agent Skills](https://agentskills.io/specification); product behavior belongs in the [Anthropic Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview), [Claude Code skills](https://code.claude.com/docs/en/skills), or [Agent SDK skills](https://code.claude.com/docs/en/agent-sdk/skills) documentation. See this knowledge base's [format guide](48-agent-skills-specification.md), [authoring guide](49-writing-and-evaluating-skills.md), and [Claude Code guide](50-claude-code-agents-and-skills.md).

**Anthropic prebuilt document Skills available through the Claude API and claude.ai:**

| Skill | ID | Functionality |
|-------|-----|-------------|
| Excel | `xlsx` | Work with spreadsheets |
| PowerPoint | `pptx` | Work with presentations |
| PDF | `pdf` | Work with PDFs |
| Word | `docx` | Work with Word documents |

These prebuilt document Skills are distinct from custom filesystem Skills in Claude Code. The API requires code execution for Skills; Claude Code discovers custom Skills from its configured filesystem locations. Do not assume a cookbook API example is a Claude Code installation recipe.

### Progressive Disclosure Architecture

The host initially exposes a skill's name and description, loads `SKILL.md` when selected, and reads references or runs scripts only as needed. This is the [Agent Skills progressive-disclosure model](https://agentskills.io/home). API tool version strings change; use the [current API Skills quickstart](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/quickstart) for runnable request code.

### Creating Custom Skills

Custom skills follow a standardized structure:

```
budget-analysis/
├── SKILL.md           # Required: YAML name/description and Markdown instructions
├── scripts/           # Optional: executable helpers
├── references/        # Optional: on-demand documentation
└── assets/            # Optional: templates and data
```

The [specification](https://agentskills.io/specification) requires `name` and `description` in YAML frontmatter, followed by Markdown instructions. Product-specific frontmatter such as Claude Code's `context: fork` is not part of the portable contract.

### File Generation Workflow

Some API Skills generate downloadable files; other skills only guide the agent's behavior. Follow the current [API Skills guide](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) for file retrieval in the API and the host's normal artifact flow elsewhere.

The cookbook includes three progressive notebooks in the `skills/notebooks/` directory that guide from basic skill use, through financial applications, to creating custom skills.

---

## 4. Multi-Step Workflows

### Fundamental Patterns

The cookbook documents five architectural patterns for orchestrating complex workflows, based on Anthropic's "Building Effective Agents" research (Erik Schluntz and Barry Zhang). Each pattern is implemented as an executable notebook with reference code.

### Prompt Chaining (Sequential Concatenation)

Decomposes a task into sequential subtasks where each step's output feeds into the next:

```python
def chain(input: str, prompts: list[str]) -> str:
    """Concatenates sequential LLM calls, passing results between steps."""
    result = input
    for i, prompt in enumerate(prompts, 1):
        result = llm_call(f"{prompt}\nInput: {result}")
    return result
```

**Typical use case**: multi-phase data transformation (extracting numerical values, conversion to percentages, sorting, formatting as a markdown table).

### Parallelization

Distributes independent subtasks across multiple concurrent LLM calls:

```python
from concurrent.futures import ThreadPoolExecutor

def parallel(prompt: str, inputs: list[str], n_workers: int = 3) -> list[str]:
    """Processes multiple inputs concurrently with the same prompt."""
    with ThreadPoolExecutor(max_workers=n_workers) as executor:
        futures = [
            executor.submit(llm_call, f"{prompt}\nInput: {x}")
            for x in inputs
        ]
        return [f.result() for f in futures]
```

**Typical use case**: impact analysis on multiple stakeholders (customers, employees, investors, suppliers) executed simultaneously.

### Routing (Dynamic Routing)

Classifies the input and directs it toward specialized paths:

```python
def route(input: str, routes: dict[str, str]) -> str:
    """Routes input to a specialized prompt."""
    selector_prompt = f"""
    Analyze this input: {input}
    Select the most appropriate team from: {list(routes.keys())}

    <reasoning>Brief explanation of the routing.</reasoning>
    <selection>Name of the chosen team</selection>
    """
    route_response = llm_call(selector_prompt)
    route_key = extract_xml(route_response, "selection").strip().lower()
    if route_key not in routes:
        raise ValueError(f"Unknown route: {route_key}")
    selected_prompt = routes[route_key]
    return llm_call(f"{selected_prompt}\nInput: {input}")
```

**Typical use case**: customer service ticketing with routing to billing, technical, account, or product.

### Orchestrator-Workers

A central orchestrator analyzes the task and dynamically delegates to specialized workers. Unlike static parallelization, the orchestrator decides at runtime which subtasks to create:

```python
class FlexibleOrchestrator:
    def __init__(self, orchestrator_prompt, worker_prompt, model):
        self.orchestrator_prompt = orchestrator_prompt
        self.worker_prompt = worker_prompt
        self.model = model

    def process(self, task: str, context: dict = None) -> dict:
        context = context or {}

        # Phase 1: the orchestrator analyzes and decomposes
        orchestrator_input = self._format_prompt(
            self.orchestrator_prompt, task=task, **context
        )
        orchestrator_response = llm_call(orchestrator_input, model=self.model)
        analysis = extract_xml(orchestrator_response, "analysis")
        tasks = parse_tasks(extract_xml(orchestrator_response, "tasks"))

        # Phase 2: each worker executes its subtask
        worker_results = []
        for task_info in tasks:
            worker_input = self._format_prompt(
                self.worker_prompt,
                original_task=task,
                task_type=task_info["type"],
                task_description=task_info["description"],
                **context
            )
            worker_response = llm_call(worker_input, model=self.model)
            worker_content = extract_xml(worker_response, "response")

            if not worker_content or not worker_content.strip():
                worker_content = f"[Error: Worker '{task_info['type']}' did not generate content]"

            worker_results.append({
                "type": task_info["type"],
                "description": task_info["description"],
                "result": worker_content
            })

        return {"analysis": analysis, "worker_results": worker_results}
```

The orchestrator uses a structured XML format to communicate the subtasks:

```xml
<analysis>
Explanation of the task decomposition.
</analysis>

<tasks>
  <task>
    <type>technical-specs</type>
    <description>Technical version with detailed specifications</description>
  </task>
  <task>
    <type>lifestyle-emotional</type>
    <description>Narrative version connecting to audience values</description>
  </task>
</tasks>
```

### Evaluator-Optimizer

An iterative cycle where one LLM generates a solution and another evaluates it, providing feedback for progressive improvement:

```python
def loop(task, evaluator_prompt, generator_prompt, max_attempts=3):
    """Sketch: generate, assess, then stop on success or a bounded limit."""
    feedback = None
    for attempt in range(max_attempts):
        result = generate(generator_prompt, task, feedback=feedback)
        passed, feedback = evaluate(evaluator_prompt, result, task)
        if passed:
            return {"status": "passed", "result": result, "attempts": attempt + 1}
    return {"status": "needs_review", "result": result, "feedback": feedback}
```

**Typical use case**: code generation and refinement. The cookbook demonstrates this pattern with the implementation of a `MinStack` with O(1) operations, where the evaluator identifies gaps in error handling, type hints, and documentation, and the generator produces iteratively improved versions.

### Pattern Comparison Table

| Pattern | Trade-off | When to Use |
|---------|------------|---------------|
| Prompt Chaining | Cost vs. Quality | Multi-phase transformations with sequential dependencies |
| Parallelization | Latency vs. Cost | Independent analyses on multiple inputs |
| Routing | Complexity vs. Precision | Context-dependent task management |
| Orchestrator-Workers | Flexibility vs. Overhead | Tasks requiring dynamic decomposition |
| Evaluator-Optimizer | Iterations vs. Quality | Progressive refinement with clear criteria |

---

## 5. Automatic Compaction

### The Context Window Problem

Long conversations and multi-step agentic workflows accumulate tokens rapidly. Context windows vary by model and configuration, so an agent processing many entities can run out of space before completing the work. The [cookbook compaction notebook](https://github.com/anthropics/claude-cookbooks/blob/main/tool_use/automatic-context-compaction.ipynb) shows one SDK workflow for summarizing earlier history when a configured threshold is crossed. Verify the current SDK option and supported models before copying its code.

### How It Works

The cookbook notebook demonstrates a client-side approach: monitor token use, request a summary when a chosen threshold is reached, replace old turns with that summary, and continue. Its summary prompt, tags, and threshold are **example implementation details**, not a universal API contract. The current Claude API also has server-side [compaction on demand](https://platform.claude.com/docs/en/build-with-claude/compaction) and [compaction at a threshold](https://platform.claude.com/docs/en/build-with-claude/compaction). They have different beta headers and continuation rules; use the corresponding current guide when implementing them. Keep task state and facts needed for the next action, then verify the continued agent can still answer questions that depend on earlier context.

### Measured Results

The cookbook demonstrates compaction with a customer service workflow that processes 5 support tickets. Each ticket goes through 7 steps (fetch, classify, research, prioritize, route, draft, complete). These are measurements from that example, not general savings or a benchmark for current models:

**Without compaction:**
- Input tokens: 204,416
- Output tokens: 4,422
- Total: 208,838 tokens
- 37 turns

**With compaction (5,000 token threshold):**
- Input tokens: 82,171
- Output tokens: 4,275
- Total: 86,446 tokens
- 26 turns
- 2 compaction events

**Observed in that run:** 58.6% fewer total tokens (122,392 fewer). Summary quality and downstream task accuracy still need evaluation.

### Example of Compacted Output

The notebook's summary carries completed work, current status, and next steps. For example:

```
<summary>
## Ticket Processing Progress Status

### Overview
Sequential processing of 5 support tickets, completing all 7 steps for each.

### Completed Tickets (2 of 5)

**TICKET-1 (Chris Davis) - COMPLETED**
- Issue: Account locked, unlock link not working
- Category: account
- Priority: high
- Team: account-services
- Status: resolved

**TICKET-2 (Chris Williams) - COMPLETED**
- Issue: Unrecognized $49.99 charge
- Category: billing
- Priority: high
- Team: billing-team
- Status: resolved

### Current Status
**TICKET-3 (John Jones) - IN PROGRESS**
- Category: product
- Steps completed: 1 (fetch), 2 (classify)
- Steps remaining: 3-7

### Next Steps
1. Complete TICKET-3
2. Fetch and process TICKET-4
3. Fetch and process TICKET-5
</summary>
```

### Choosing a Trigger

Set a trigger from the active model's context limit, reserved response space, tool output size, and how much exact recent history the task needs. The notebook's 3,000- and 5,000-token thresholds are demonstration settings. Check actual usage and run continuation tests before choosing a production threshold. If the application needs exact audit history, retain the original transcript outside the compressed model context.

### When to Use (and Not Use) Compaction

**Ideal for:** sequential processing (ticket queues, batch operations), multi-phase workflows with natural checkpoints, extended analysis sessions, batch operations on independent entities.

**Avoid summarizing unnecessarily:** a short task may not benefit. If the task needs exact earlier wording, preserve those turns or retrieve them from an external record; a summary can lose detail. Compare server-side compaction, context editing, and client-side summarization for the specific application.

---

## 6. Advanced Patterns

### 6.1 Structured Output and JSON Mode

Older cookbook examples show parsing delimiters, assistant prefills, or XML wrappers. Those are historical prompt-level techniques, not the preferred way to guarantee schema-conformant JSON. The current Claude API supports [structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) through `output_config.format` with `type: "json_schema"` and strict tool use through `strict: true`. Use the current API reference for supported schemas and model compatibility. Prefilling is incompatible with JSON outputs, and slicing text between braces cannot guarantee valid data.

### 6.2 Streaming Responses

The cookbook covers response streaming to reduce user-perceived latency. With streaming, tokens are sent as they are generated, allowing the response to be displayed progressively. This is particularly important for agents that produce long responses or perform extended reasoning.

The Python SDK supports streaming via the `stream()` method:

```python
with client.messages.stream(
    model=model,
    max_tokens=4096,
    messages=messages
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
```

When combining streaming with tool use, the flow becomes more complex because both text blocks and tool_use blocks must be handled as they arrive. The recommended pattern is to accumulate the tool_use blocks, execute them, and then resume streaming with the results.

### 6.3 Error Recovery

The cookbook adopts several error recovery strategies in the agent loop:

**Tool level**: tool functions return descriptive error messages instead of exceptions. A `get_customer_info` tool that does not find the customer returns `"Customer not found"` as a string, allowing Claude to handle the error in the conversation.

**Validation level**: with Pydantic, validation errors are caught before tool execution, avoiding side effects from malformed inputs.

**Worker level (Orchestrator-Workers)**: if a worker fails to generate content, the pattern inserts an explicit error message:

```python
if not worker_content or not worker_content.strip():
    worker_content = f"[Error: Worker '{task_info['type']}' did not generate content]"
```

**Loop level (Evaluator-Optimizer)**: the pattern maintains a `memory` of all previous attempts, providing complete context to the generator to avoid repeating errors.

### 6.4 Parallel Tool Calls

Claude can return multiple `tool_use` blocks in one response. For independent calls, execute them concurrently in the client and return one `tool_result` per ID in the following user message. Calls with dependencies must wait for earlier results. A custom `batch_tool` can be useful when the application needs one constrained interface, but wrapping calls does not make them parallel: the old cookbook-style loop with `for invocation ... process_tool_call(...)` executes serially. Measure round trips and latency rather than assuming a meta-tool is faster. [Parallel tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use) · [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)

### 6.5 Prompt Caching

Prompt caching reuses a matching prompt prefix across requests. It can reduce latency and input cost when substantial context repeats, but savings depend on the model, prefix length, TTL, and hit rate. The [current prompt-caching guide](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) defines the API, eligibility, and pricing.

**Automatic caching (recommended):**
```python
response = client.messages.create(
    model=model,
    max_tokens=300,
    cache_control={"type": "ephemeral"},
    messages=[{"role": "user", "content": prompt_with_large_context}]
)
```

**Explicit breakpoints (granular control):**
```python
response = client.messages.create(
    model=model,
    max_tokens=300,
    system=[{
        "type": "text",
        "text": system_message,
        "cache_control": {"type": "ephemeral"}
    }],
    messages=[{
        "role": "user",
        "content": user_query
    }]
)
```

**Measured in one cookbook example with about 187K tokens of text:**

| Scenario | Time | Input Tokens | Cache Write | Cache Read |
|----------|-------|-------------|-------------|------------|
| Without cache | 4.89s | 187,364 | - | - |
| First call (write) | 4.28s | 3 | 187,361 | - |
| Cache hit | 1.48s | 3 | - | 187,361 |

That example's cache-hit request took 1.48 seconds versus 4.89 seconds without caching. Do not assume this speedup or a near-100% hit rate in other workloads. Automatic caching places a breakpoint at the last eligible block; for requests with a changing suffix, an explicit breakpoint after a stable prefix may yield better hits. The default TTL is five minutes, with a one-hour option at additional cost. Check current per-model minimum lengths, breakpoint limits, and prices in the [official guide](https://platform.claude.com/docs/en/build-with-claude/prompt-caching).

### 6.6 Extended Thinking

The `extended_thinking/` directory contains two notebooks documenting Claude's extended reasoning:

- **extended_thinking.ipynb**: fundamental patterns for enabling deep reasoning on complex problems, analysis, and logical deductions.
- **extended_thinking_with_tool_use.ipynb**: combination of extended reasoning with tool calling, allowing Claude to reason about when and how to use external tools before invoking them.

These patterns are particularly effective for code generation and analysis, mathematical reasoning, and agentic systems that benefit from an internal planning phase.

### 6.7 Tool Search with Embeddings

When the number of available tools is very large, passing all of them in the API request is inefficient and consumes context window. The cookbook proposes two approaches:

**Semantic search with embeddings**: embeddings are generated for tool descriptions, and given the user message, only the relevant tools are dynamically selected via cosine similarity. This allows scaling to hundreds of tools while keeping token consumption low.

**Alternative approaches**: the `tool_search_alternate_approaches.ipynb` notebook explores different strategies such as hierarchical tool categorization and keyword matching-based selection.

---

## 7. Practical Recipes for Agent Builders

### 7.1 Customer Service Agent

**File**: `tool_use/customer_service_agent.ipynb`

The most complete recipe for those building conversational agents. It implements a customer support agent with three tools (retrieve customer info, order details, cancel order) and a complete agent loop. The pattern shows how Claude autonomously decides which tools to invoke based on the user's request, handles multi-step (first retrieves info, then executes the action), and produces a natural response that integrates the tool results.

### 7.2 Programmatic Tool Calling (PTC)

**File**: `tool_use/programmatic_tool_calling_ptc.ipynb`

Programmatic tool calling lets Claude write code inside a code-execution container that calls eligible client tools, filters intermediate results, and reduces model round trips. The client still executes and validates each paused tool call. It requires the code execution tool and appropriate `allowed_callers`; the setting guides presentation but is not an authorization boundary. This differs from ordinary client-side orchestration, where the application itself decides each call. [Current PTC guide](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling)

### 7.3 Memory Cookbook

**File**: `tool_use/memory_cookbook.ipynb` and `tool_use/memory_tool.py`

Implements persistent memory patterns for stateful agents. Includes a reusable memory tool that allows Claude to save and retrieve information between sessions, crucial for agents that must maintain context across previous interactions.

### 7.4 Vision with Tool Use

**File**: `tool_use/vision_with_tools.ipynb`

Combines Claude's vision capabilities with tool use, allowing image processing followed by execution of actions based on visual analysis. Useful for document processing workflows, data extraction from screenshots, and automated visual content analysis.

### 7.5 Structured Data Extraction

**File**: `tool_use/extracting_structured_json.ipynb`

Shows the older technique of asking Claude to fill a tool's input schema. For current applications that need schema-conformant JSON, prefer [structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) with `output_config.format`; use `strict: true` for validated tool inputs. A forced tool call without strict validation does not by itself guarantee every schema constraint.

### 7.6 RAG (Retrieval Augmented Generation)

**File**: `capabilities/retrieval_augmented_generation/`

Complete patterns for augmenting Claude with external knowledge. Includes integrations with Pinecone for vector databases, Wikipedia search, and web page reading. Fundamental for agents needing to access updated or domain-specific knowledge not present in Claude's training.

### 7.7 Sub-Agents

**File**: `multimodal/using_sub_agents.ipynb`

Demonstrates delegation of bounded preprocessing to a different model. Treat the model choice as an example; measure quality, latency, and cost on the target task rather than assuming a smaller model always improves the overall result. This API notebook is distinct from Claude Code's [file-defined subagents](https://code.claude.com/docs/en/sub-agents).

### 7.8 Building Evaluations

**File**: `misc/building_evals.ipynb`

Framework to automate the evaluation of prompt and response quality. Essential for those building production agents who need objective metrics to iterate on prompts and measure regressions.

### 7.9 Moderation Filter

**File**: `misc/building_moderation_filter.ipynb`

Implements a content moderation filter using Claude as a classifier. Critical pattern for consumer-facing applications where inappropriate content must be filtered before being returned to the user.

---

## 8. Resources and References

### Repository and Code

- **Claude Cookbooks**: https://github.com/anthropics/claude-cookbooks
- **Anthropic Courses**: https://github.com/anthropics/courses
- **Claude API Fundamentals**: https://github.com/anthropics/courses/tree/master/anthropic_api_fundamentals
- **Anthropic on AWS**: https://github.com/aws-samples/anthropic-on-aws

### Official Documentation

- **Claude Platform documentation**: https://platform.claude.com/docs/en/home
- **API Reference**: https://platform.claude.com/docs/en/api/overview
- **Claude Code documentation**: https://code.claude.com/docs/en/overview

### Reference Research

- **Building Effective Agents** (Erik Schluntz, Barry Zhang) - The foundational paper on agentic patterns that inspired the `patterns/agents/` directory. Available at https://anthropic.com/research/building-effective-agents

### Community

- **Anthropic Discord**: https://www.anthropic.com/discord
- **GitHub Issues**: https://github.com/anthropics/claude-cookbooks/issues - To report bugs, propose new recipes, or contribute

### Integrations Documented in the Cookbook

| Service | Type | Notebook |
|----------|------|----------|
| Pinecone | Vector Database | `third_party/Pinecone/rag_using_pinecone.ipynb` |
| Voyage AI | Embeddings | `third_party/VoyageAI/how_to_create_embeddings.md` |
| Wikipedia | Knowledge Base | `third_party/Wikipedia/wikipedia-search-cookbook.ipynb` |
| Stable Diffusion | Image Generation | `misc/illustrated_responses.ipynb` |

### Version Notes

Recipes and API features evolve independently. Check the specific notebook's commit date, then compare its model ID, SDK calls, beta headers, and tool versions with the current [Claude API documentation](https://platform.claude.com/docs/en/api/overview) before using it in production.
