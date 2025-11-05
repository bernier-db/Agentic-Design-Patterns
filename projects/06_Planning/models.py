"""Pydantic models for structured plan specifications."""

from typing import List, Optional
from pydantic import BaseModel, Field


class StepSpec(BaseModel):
    """Specification for a single execution step."""
    
    id: str = Field(description="Unique identifier for the step")
    title: str = Field(description="Short title of the step")
    description: str = Field(description="Detailed description of what this step does")
    tool_hint: Optional[str] = Field(
        default=None,
        description="Suggested tool to use for this step (if applicable)"
    )
    expected_output: Optional[str] = Field(
        default=None,
        description="Description of expected output from this step"
    )


class PlanSpec(BaseModel):
    """Complete plan specification with steps and metadata."""
    
    goal: str = Field(description="The overall goal this plan aims to achieve")
    steps: List[StepSpec] = Field(
        description="List of sequential steps to execute",
        min_length=1
    )
    max_total_steps: Optional[int] = Field(
        default=None,
        description="Maximum number of steps allowed (for validation)"
    )

