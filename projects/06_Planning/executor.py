"""Executor module for executing plan steps using available tools."""

from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    ToolMessage,
    BaseMessage,
)
from langchain_core.tools import BaseTool
from models import PlanSpec
import json


class Executor:
    """Executes plan steps using available tools."""
    
    def __init__(
        self,
        tools: List[BaseTool],
        model: str = "gpt-4o-mini",
        temperature: float = 0.3,
        llm: Optional[BaseChatModel] = None
    ):
        """Initialize the executor with tools and LLM.
        
        Args:
            tools: List of available tools for execution
            model: The model name to use (if llm is not provided)
            temperature: The temperature for the model (if llm is not provided)
            llm: Optional pre-configured LLM instance
        """
        self.tools = {tool.name: tool for tool in tools}
        
        if llm:
            self.llm = llm
        else:
            self.llm = ChatOpenAI(model=model, temperature=temperature)
        
        # Bind tools to LLM
        self.llm_with_tools = self.llm.bind_tools(tools)
        
        self.conversation_history: List[BaseMessage] = []
    
    def execute_step(self, step: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Execute a single plan step.
        
        Args:
            step: The step description to execute
            context: Optional context from previous steps
            
        Returns:
            The result of executing the step
        """
        print(f"\n⚡ Executing: {step}")
        
        # Build system message with available tools
        tools_description = "\n".join([
            f"- {name}: {tool.description}" 
            for name, tool in self.tools.items()
        ])
        
        system_message = f"""You are an execution agent. Your job is to execute the given step 
        using the available tools when necessary.
        
        Available Tools:
        {tools_description}
        
        Execute the step. If you need to use a tool, call it. Otherwise, provide a direct response.
        """
        
        # Add context if provided
        user_message_content = step
        if context:
            context_str = "\n".join([
                f"{key}: {value}" 
                for key, value in context.items()
            ])
            user_message_content = f"Context from previous steps:\n{context_str}\n\nStep to execute: {step}"
        
        # Build messages
        messages: List[BaseMessage] = [SystemMessage(content=system_message)]
        
        # Add conversation history (excluding ToolMessage and AIMessage with tool_calls)
        # Only include HumanMessage and AIMessage without tool_calls for context
        filtered_history: List[BaseMessage] = []
        for msg in self.conversation_history[-10:]:
            if isinstance(msg, HumanMessage):
                filtered_history.append(msg)
            elif isinstance(msg, AIMessage):
                # Only include AIMessage if it doesn't have tool_calls
                # (tool_calls require corresponding ToolMessages which can't be reused)
                if not (hasattr(msg, "tool_calls") and msg.tool_calls):
                    filtered_history.append(msg)
            elif isinstance(msg, SystemMessage):
                # Skip system messages from history (we already have one)
                pass
        
        messages.extend(filtered_history[-5:])  # Keep last 5 filtered messages
        
        messages.append(HumanMessage(content=user_message_content))
        
        # Get LLM response
        response = self.llm_with_tools.invoke(messages)
        messages.append(response)
        
        # Handle tool calls
        if hasattr(response, "tool_calls") and response.tool_calls:
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call.get("args", {})
                tool_call_id = tool_call.get("id", "")
                
                if tool_name in self.tools:
                    print(f"  🔧 Using tool: {tool_name}")
                    tool_result = self.tools[tool_name].invoke(tool_args)
                    
                    # Add tool message to conversation
                    tool_message = ToolMessage(
                        content=json.dumps(tool_result) if isinstance(tool_result, dict) else str(tool_result),
                        tool_call_id=tool_call_id
                    )
                    messages.append(tool_message)
                    
                    # Get final response from LLM
                    final_response = self.llm_with_tools.invoke(messages)
                    messages.append(final_response)
                    
                    result_str = final_response.content if hasattr(final_response, "content") else str(tool_result)
                    result = str(result_str) if result_str else str(tool_result)
                else:
                    result = f"Unknown tool: {tool_name}"
        else:
            result_str = response.content if hasattr(response, "content") else str(response)
            result = str(result_str) if result_str else str(response)
        
        # Update conversation history with only non-ToolMessage messages
        # ToolMessage can't be reused in future contexts
        # Also exclude AIMessage with tool_calls (they need corresponding ToolMessages)
        new_history: List[BaseMessage] = []
        for msg in messages[1:]:  # Skip system message
            if isinstance(msg, (HumanMessage, SystemMessage)):
                new_history.append(msg)
            elif isinstance(msg, AIMessage):
                # Only add AIMessage if it doesn't have tool_calls
                if not (hasattr(msg, "tool_calls") and msg.tool_calls):
                    new_history.append(msg)
        
        self.conversation_history.extend(new_history)
        
        print(f"  ✅ Result: {result[:100]}..." if len(result) > 100 else f"  ✅ Result: {result}")
        
        return str(result)
    
    def execute_plan(self, plan: PlanSpec, context: Optional[Dict[str, Any]] = None) -> List[str]:
        """Execute a complete plan step by step.
        
        Args:
            plan: PlanSpec object with steps to execute
            context: Optional initial context
            
        Returns:
            List of results for each step
        """
        results = []
        current_context = context or {}
        
        for i, step in enumerate(plan.steps, 1):
            print(f"\n📍 Step {i}/{len(plan.steps)} [{step.id}]")
            
            # Build step description with metadata
            step_description = f"{step.title}: {step.description}"
            if step.tool_hint:
                step_description += f" (suggested tool: {step.tool_hint})"
            
            result = self.execute_step(step_description, current_context)
            results.append(result)
            
            # Update context with step result
            current_context[f"step_{step.id}_result"] = result
            current_context[f"step_{i}_result"] = result
        
        return results
    
    def reset(self):
        """Reset the conversation history."""
        self.conversation_history = []

