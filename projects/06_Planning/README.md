# Planning Design Pattern

This project demonstrates the **Planning Design Pattern** as explained by Antonio Gulli in "Agentic Design Patterns: A Hands-On Guide to Building Intelligent Systems".

## Overview

The Planning pattern separates the process of creating a plan from executing it. This architecture consists of:

1. **Planner**: A component that analyzes user queries and generates a step-by-step execution plan
2. **Executor**: A component that executes each step of the plan using available tools

This separation of concerns allows for:
- Better handling of complex, multi-step tasks
- Ability to refine plans based on execution results
- Modular and maintainable code architecture
- Clear separation between planning logic and execution logic

## Architecture

```
┌─────────────┐
│ User Query  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Planner   │ ───► Generates structured PlanSpec (Pydantic)
│  (LLM with  │      with StepSpec for each step
│structured   │
│  output)    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Executor   │ ───► Executes each StepSpec using tools
│  (LLM with  │      Maintains context between steps
│tool calling)│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Results   │ ───► Step-by-step execution results
└─────────────┘
```

## Components

### 1. Models (`models.py`)

Defines Pydantic models for structured plan specifications:

- **`StepSpec`**: Specification for a single execution step
  - `id`: Unique identifier
  - `title`: Short title
  - `description`: Detailed description
  - `tool_hint`: Suggested tool to use
  - `expected_output`: Expected output description

- **`PlanSpec`**: Complete plan specification
  - `goal`: Overall goal description
  - `steps`: List of StepSpec objects
  - `max_total_steps`: Optional maximum steps limit

### 2. Planner (`planner.py`)

The `Planner` class uses an LLM with **structured output** (LangChain v1) to:
- Analyze user queries
- Break down complex tasks into sequential steps
- Generate structured `PlanSpec` objects with Pydantic validation
- Optionally refine plans based on execution results

**Key Methods:**
- `create_plan(user_query, available_tools)`: Generates a `PlanSpec` with structured steps
- `refine_plan(original_plan, execution_results)`: Refines the `PlanSpec` based on results

**Technology**: Uses `with_structured_output(PlanSpec)` for type-safe plan generation

### 3. Executor (`executor.py`)

The `Executor` class:
- Takes a `PlanSpec` and executes each `StepSpec` sequentially
- Uses LLM with **tool calling** to intelligently use available tools
- Maintains conversation context between steps
- Returns results for each step

**Key Methods:**
- `execute_step(step_description, context)`: Executes a single step description
- `execute_plan(plan_spec, context)`: Executes a complete `PlanSpec`

**Technology**: Uses `bind_tools()` for OpenAI function calling

### 4. Tools (`tools.py`)

Provides a set of executable tools using LangChain's `@tool` decorator:
- `search_web`: Search for information using DuckDuckGo
- `calculate`: Perform mathematical calculations safely
- `save_to_file`: Save content to a file
- `read_file`: Read content from a file

### 5. Main Workflow (`main.py`)

Orchestrates the planning and execution process:
1. Creates a plan from user query
2. Executes the plan step by step
3. Optionally refines the plan based on results
4. Generates a final summary

## Usage

### Basic Usage

```python
from planner import Planner
from executor import Executor
from tools import get_all_tools
from models import PlanSpec

# Initialize components
tools = get_all_tools()
planner = Planner()
executor = Executor(tools=tools)

# Create structured plan (returns PlanSpec)
user_query = "Search for Python info, calculate 10*5, and save results"
plan: PlanSpec = planner.create_plan(user_query, [tool.name for tool in tools])

# Execute plan (returns list of step results)
results = executor.execute_plan(plan)

# Access structured plan data
print(f"Goal: {plan.goal}")
for step in plan.steps:
    print(f"  - {step.title}: {step.description}")
    if step.tool_hint:
        print(f"    Suggested tool: {step.tool_hint}")
```

### Using the Workflow Class

```python
from main import PlanningWorkflow
from models import PlanSpec

workflow = PlanningWorkflow()
result = workflow.run(
    "Search for information about LangChain and save it to a file",
    enable_refinement=True
)

# Access structured plan
plan: PlanSpec = result["plan"]
print(f"Goal: {plan.goal}")
print(f"Number of steps: {len(plan.steps)}")

# Access execution results
for i, step_result in enumerate(result["execution_results"], 1):
    print(f"Step {i} result: {step_result[:100]}...")
```

### Running the Demo

```bash
python main.py
```

The script will:
1. Show example queries
2. Let you select an example or enter your own query
3. Optionally enable plan refinement
4. Execute the planning and execution workflow
5. Display detailed results

## Example Workflow

**Input Query:**
```
"Search for information about Python programming, calculate 25 * 4, 
and save the results to a file called results.txt"
```

**Generated Plan (PlanSpec):**
```python
PlanSpec(
    goal="Gather information about Python programming, perform a calculation, and save the results",
    steps=[
        StepSpec(
            id="step_1",
            title="Search for Python Programming Information",
            description="Use the search_web tool to find relevant information about Python programming",
            tool_hint="search_web",
            expected_output="Python programming information"
        ),
        StepSpec(
            id="step_2",
            title="Calculate 25 multiplied by 4",
            description="Use the calculate tool to perform the mathematical operation",
            tool_hint="calculate",
            expected_output="Numerical result: 100"
        ),
        StepSpec(
            id="step_3",
            title="Save Results to a File",
            description="Use the save_to_file tool to create results.txt",
            tool_hint="save_to_file",
            expected_output="File saved confirmation"
        )
    ]
)
```

**Execution:**
- Step 1: LLM calls `search_web` tool to find Python information
- Step 2: LLM calls `calculate` tool to compute 25 * 4
- Step 3: LLM calls `save_to_file` tool to save results

## Requirements

- Python 3.8+
- **LangChain v1.0+** (with structured output support)
- **Pydantic v2.0+** (for structured data models)
- OpenAI API key (set in `.env` file)

Install dependencies:
```bash
pip install -r requirements.txt
```

**Dependencies:**
- `langchain-core>=1.0.3`: Core LangChain functionality
- `langchain-openai>=1.0.2`: OpenAI integration with structured output
- `langchain-community>=0.4.1`: Community tools (DuckDuckGo search)
- `pydantic>=2.12.3`: Data validation and structured output
- `python-dotenv>=1.2.1`: Environment variable management

## Design Principles

This implementation follows clean code principles:

1. **Single Responsibility**: Each class has one clear purpose
   - `Planner`: Only handles plan generation with structured output
   - `Executor`: Only handles plan execution with tool calling
   - `Models`: Only defines data structures (Pydantic models)
   - `Tools`: Only defines executable tools

2. **Separation of Concerns**: Planning logic is completely separate from execution logic

3. **Type Safety**: Uses Pydantic models for structured data validation

4. **Structured Output**: Leverages LangChain v1's structured output for reliable plan generation

5. **Testability**: Each component can be tested independently

6. **Modularity**: Easy to add new tools or modify planning/execution logic

## Extending the Pattern

### Adding New Tools

1. Create a new tool function in `tools.py`:
```python
@tool
def my_new_tool(param: str) -> str:
    """Tool description."""
    # Implementation
    return result
```

2. Add it to `get_all_tools()` function

### Customizing the Planner

Override the `Planner` class to customize:
- Plan format
- Planning strategy
- Refinement logic

### Customizing the Executor

Override the `Executor` class to customize:
- Execution strategy
- Error handling
- Context management

## Project Structure

```
06_Planning/
├── main.py              # Main workflow orchestrator
├── planner.py           # Planner with structured output
├── executor.py          # Executor with tool calling
├── models.py            # Pydantic models (PlanSpec, StepSpec)
├── tools.py             # Executable tools definitions
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── n8n_workflow_design.md  # n8n workflow implementation guide
```

## n8n Integration

This pattern can be implemented in n8n workflows. See `n8n_workflow_design.md` for:
- Complete node-by-node workflow description
- 23 nodes configuration
- Tool calling implementation
- Loop and context management
- Error handling strategies

## Key Features

### Structured Output (LangChain v1)
- Uses `with_structured_output(PlanSpec)` for type-safe plan generation
- Automatic Pydantic validation
- Reliable JSON parsing without manual parsing

### Tool Calling
- Uses OpenAI function calling (`bind_tools()`)
- Intelligent tool selection by LLM
- Automatic tool result integration

### Context Management
- Maintains conversation context between steps
- Filters out ToolMessage from history (can't be reused)
- Preserves important context for subsequent steps

## References

- Antonio Gulli, "Agentic Design Patterns: A Hands-On Guide to Building Intelligent Systems"
- [LangChain v1 Documentation](https://python.langchain.com/docs/get_started/introduction)
- [LangChain Structured Output](https://python.langchain.com/docs/how_to/structured_output/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

