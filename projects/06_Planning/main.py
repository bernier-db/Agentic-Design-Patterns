#!/usr/bin/env python3
"""
Planning Design Pattern Demo

This demonstrates the Planning design pattern as explained by Antonio Gulli:
- A Planner that creates a step-by-step execution plan from user queries
- An Executor that executes each step using available tools
- Separation of concerns: planning vs execution

This pattern is useful for complex tasks that require multiple steps and tool usage.
"""

import sys
from typing import List, Dict, Any
from dotenv import load_dotenv
from planner import Planner
from executor import Executor
from tools import get_all_tools
from models import PlanSpec

load_dotenv()


def is_interactive() -> bool:
    """Check if stdin is available for interactive input."""
    try:
        return sys.stdin.isatty()
    except (AttributeError, OSError):
        return False


class PlanningWorkflow:
    """Orchestrates the planning and execution workflow."""
    
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        temperature: float = 0.3
    ):
        """Initialize the planning workflow.
        
        Args:
            model: The LLM model to use for both planner and executor
            temperature: The temperature setting for the LLM
        """
        # Initialize tools
        tools = get_all_tools()
        tool_names = [tool.name for tool in tools]
        
        # Initialize planner and executor
        self.planner = Planner(model=model, temperature=temperature)
        self.executor = Executor(tools=tools, model=model, temperature=temperature)
        
        self.tool_names = tool_names
    
    def run(self, user_query: str, enable_refinement: bool = False) -> Dict[str, Any]:
        """Run the complete planning and execution workflow.
        
        Args:
            user_query: The user's query or task description
            enable_refinement: Whether to enable plan refinement based on execution results
            
        Returns:
            A dictionary containing the plan, execution results, and final output
        """
        print("=" * 60)
        print("🧠 Planning Design Pattern - Planner-Executor")
        print("=" * 60)
        
        # Step 1: Create plan
        print("\n📋 Step 1: Creating execution plan...")
        plan = self.planner.create_plan(user_query, self.tool_names)
        
        print(f"\n✅ Generated Plan ({len(plan.steps)} steps):")
        print(f"Goal: {plan.goal}")
        for i, step in enumerate(plan.steps, 1):
            tool_hint = f" (tool: {step.tool_hint})" if step.tool_hint else ""
            print(f"  {i}. [{step.id}] {step.title}: {step.description}{tool_hint}")
        
        # Step 2: Execute plan
        print("\n⚙️  Step 2: Executing plan...")
        results = self.executor.execute_plan(plan)
        
        # Step 3: Optional plan refinement
        if enable_refinement and len(results) > 0:
            print("\n🔄 Step 3: Refining plan based on execution results...")
            refined_plan = self.planner.refine_plan(plan, results)
            
            if refined_plan != plan:
                print(f"\n✅ Refined Plan ({len(refined_plan.steps)} steps):")
                for i, step in enumerate(refined_plan.steps, 1):
                    tool_hint = f" (tool: {step.tool_hint})" if step.tool_hint else ""
                    print(f"  {i}. [{step.id}] {step.title}: {step.description}{tool_hint}")
                
                # Execute refined plan
                print("\n⚙️  Executing refined plan...")
                refined_results = self.executor.execute_plan(refined_plan)
                results.extend(refined_results)
        
        # Step 4: Generate final summary
        print("\n📊 Step 4: Generating final summary...")
        final_summary = self._generate_summary(user_query, plan, results)
        
        print("\n" + "=" * 60)
        print("✅ Workflow Completed")
        print("=" * 60)
        
        return {
            "user_query": user_query,
            "plan": plan,
            "execution_results": results,
            "final_summary": final_summary
        }
    
    def _generate_summary(self, query: str, plan: PlanSpec, results: List[str]) -> str:
        """Generate a summary of the planning and execution process.
        
        Args:
            query: The original user query
            plan: The execution plan
            results: The execution results
            
        Returns:
            A summary string
        """
        summary = f"""
Planning & Execution Summary
============================

Original Query: {query}
Goal: {plan.goal}

Plan Steps Executed: {len(plan.steps)}
Results Generated: {len(results)}

Final Results:
"""
        for i, result in enumerate(results, 1):
            step_info = f"[{plan.steps[i-1].id}] {plan.steps[i-1].title}" if i <= len(plan.steps) else f"Step {i}"
            summary += f"\n{step_info} Result: {result[:150]}..." if len(result) > 150 else f"\n{step_info} Result: {result}"
        
        return summary
    
    def reset(self):
        """Reset the executor's conversation history."""
        self.executor.reset()


def main():
    """Main function demonstrating the planning workflow."""
    
    # Example queries
    example_queries = [
        "Search for information about Python programming, calculate 25 * 4, and save the results to a file called results.txt",
        "Calculate 10 + 5 + 3, then read the file results.txt if it exists",
        "Search for information about machine learning and save it to ml_info.txt"
    ]
    
    print("Planning Design Pattern Demo\n")
    print("Available example queries:")
    for i, query in enumerate(example_queries, 1):
        print(f"  {i}. {query}")
    
    print("\n" + "-" * 60)
    
    # Get user input (or use default in non-interactive mode)
    if is_interactive():
        choice = input("\nSelect an example (1-3) or enter your own query: ").strip()
        
        if choice in ["1", "2", "3"]:
            user_query = example_queries[int(choice) - 1]
            print(f"\nUsing example query: {user_query}")
        else:
            user_query = choice if choice else example_queries[0]
            print(f"\nUsing custom query: {user_query}")
        
        # Ask about refinement
        enable_refinement = input("\nEnable plan refinement? (y/n): ").strip().lower() == "y"
    else:
        # Non-interactive mode: use default example
        user_query = example_queries[0]
        enable_refinement = False
        print(f"\nNon-interactive mode: Using default example query: {user_query}")
        print("Plan refinement disabled")
    
    # Run workflow
    workflow = PlanningWorkflow()
    result = workflow.run(user_query, enable_refinement=enable_refinement)
    
    # Display final summary
    print("\n" + result["final_summary"])
    
    # Display plan and results
    print("\n" + "=" * 60)
    print("Detailed Results")
    print("=" * 60)
    print("\nPlan:")
    print(f"Goal: {result['plan'].goal}")
    for i, step in enumerate(result["plan"].steps, 1):
        tool_hint = f" (tool: {step.tool_hint})" if step.tool_hint else ""
        print(f"  {i}. [{step.id}] {step.title}: {step.description}{tool_hint}")
    
    print("\nExecution Results:")
    for i, exec_result in enumerate(result["execution_results"], 1):
        print(f"  Step {i}: {exec_result[:200]}..." if len(exec_result) > 200 else f"  Step {i}: {exec_result}")


if __name__ == "__main__":
    main()

