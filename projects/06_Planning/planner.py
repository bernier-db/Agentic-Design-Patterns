"""Planner module for generating execution plans from user queries."""

from typing import List, Optional
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from langchain_core.language_models import BaseChatModel
from models import PlanSpec, StepSpec


class Planner:
    """Generates execution plans from user queries using LLM."""
    
    def __init__(
        self, 
        model: str = "gpt-4o-mini", 
        temperature: float = 0.3,
        llm: Optional[BaseChatModel] = None
    ):
        """Initialize the planner with LLM configuration.
        
        Args:
            model: The model name to use (if llm is not provided)
            temperature: The temperature for the model (if llm is not provided)
            llm: Optional pre-configured LLM instance
        """
        if llm:
            self.llm = llm
        else:
            self.llm = ChatOpenAI(model=model, temperature=temperature)
        
        self.json_parser = JsonOutputParser()
        self.str_parser = StrOutputParser()
    
    def create_plan(self, user_query: str, available_tools: List[str]) -> PlanSpec:
        """Create a structured execution plan from a user query.
        
        Args:
            user_query: The user's query or task description
            available_tools: List of available tool names
            
        Returns:
            A PlanSpec object with structured plan steps
        """
        prompt = ChatPromptTemplate.from_template(
            """You are a planning agent. Your job is to break down a user's query into a 
            clear, sequential execution plan.
            
            User Query: {query}
            
            Available Tools: {tools}
            
            Create a step-by-step plan to accomplish this task. Each step should be:
            - Specific and actionable
            - Clear about which tool to use (if applicable)
            - Sequential (steps should build on previous steps)
            - Focused on accomplishing the user's goal
            
            For each step, provide:
            - id: A unique identifier (e.g., "step_1", "step_2")
            - title: A short title
            - description: A detailed description of what to do
            - tool_hint: Which tool to use (if applicable, from: {tools})
            - expected_output: What output is expected from this step
            
            Plan:
            """
        )
        
        tools_str = ", ".join(available_tools)
        
        # Use structured output with Pydantic model
        structured_llm = self.llm.with_structured_output(PlanSpec)
        chain = prompt | structured_llm
        
        try:
            plan_spec = chain.invoke({
                "query": user_query,
                "tools": tools_str
            })
            
            # with_structured_output should return PlanSpec, but ensure it
            if isinstance(plan_spec, PlanSpec):
                return plan_spec
            elif isinstance(plan_spec, dict):
                return PlanSpec(**plan_spec)
            else:
                # Convert if it's a BaseModel with model_dump
                return PlanSpec(**plan_spec.model_dump())  # type: ignore
            
        except Exception as e:
            # Fallback: use JSON parser if structured output fails
            print(f"⚠️  Structured output failed, using JSON parser: {e}")
            chain = prompt | self.llm | self.json_parser
            
            try:
                plan_dict = chain.invoke({
                    "query": user_query,
                    "tools": tools_str
                })
                
                # Convert dict to PlanSpec
                if isinstance(plan_dict, dict):
                    return PlanSpec(**plan_dict)
                else:
                    # Fallback: create simple plan from list of strings
                    steps = []
                    if isinstance(plan_dict, list):
                        for i, step_str in enumerate(plan_dict, 1):
                            steps.append(StepSpec(
                                id=f"step_{i}",
                                title=f"Step {i}",
                                description=str(step_str),
                                tool_hint=None,
                                expected_output=None
                            ))
                    else:
                        steps.append(StepSpec(
                            id="step_1",
                            title="Execute task",
                            description=str(plan_dict),
                            tool_hint=None,
                            expected_output=None
                        ))
                    
                    return PlanSpec(goal=user_query, steps=steps)
                    
            except Exception as e2:
                # Final fallback: create minimal plan
                print(f"⚠️  JSON parsing also failed, creating minimal plan: {e2}")
                return PlanSpec(
                    goal=user_query,
                    steps=[StepSpec(
                        id="step_1",
                        title="Execute task",
                        description=user_query,
                        tool_hint=None,
                        expected_output=None
                    )]
                )
    
    def refine_plan(self, original_plan: PlanSpec, execution_results: List[str]) -> PlanSpec:
        """Refine the plan based on execution results.
        
        Args:
            original_plan: The original PlanSpec
            execution_results: Results from executing previous steps
            
        Returns:
            A refined or updated PlanSpec
        """
        prompt = ChatPromptTemplate.from_template(
            """You are a planning agent. Review the execution results and refine the plan.
            
            Original Plan:
            Goal: {goal}
            Steps:
            {plan}
            
            Execution Results So Far:
            {results}
            
            Based on these results, refine or update the remaining steps. Maintain the same 
            structure with id, title, description, tool_hint, and expected_output for each step.
            
            Refined Plan:
            """
        )
        
        plan_str = "\n".join([
            f"  {i+1}. [{step.id}] {step.title}: {step.description}"
            for i, step in enumerate(original_plan.steps)
        ])
        results_str = "\n".join([f"Step {i+1}: {result}" for i, result in enumerate(execution_results)])
        
        structured_llm = self.llm.with_structured_output(PlanSpec)
        chain = prompt | structured_llm
        
        try:
            refined_plan = chain.invoke({
                "goal": original_plan.goal,
                "plan": plan_str,
                "results": results_str
            })
            
            # with_structured_output should return PlanSpec, but ensure it
            if isinstance(refined_plan, PlanSpec):
                return refined_plan
            elif isinstance(refined_plan, dict):
                return PlanSpec(**refined_plan)
            else:
                # Convert if it's a BaseModel with model_dump
                return PlanSpec(**refined_plan.model_dump())  # type: ignore
                
        except (ValueError, KeyError, TypeError) as e:
            print(f"⚠️  Plan refinement failed: {e}")
            return original_plan

