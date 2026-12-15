# This Python code uses the Pydantic library to define structured data schemas (models). 
# These models are typically used for Structured Outputs in an LLM-powered customer support system—forcing an AI model 
# to respond in a predictable, validated JSON format rather than unstructured text.

from typing import Literal 
from pydantic import BaseModel, Field

# Creates a reusable type alias. 
# Any field typed as Section must strictly be one of those five exact strings.
Section = Literal[
    "paddle-boards",
    "shelving",
    "returns-and-warranty",
    "shipping",
    "other"
]

# Used in a routing/triage step to categorize an incoming customer message before deciding how to handle it.
class Classification(BaseModel):
    # Requires a section field matching one of the five values defined in the Section type alias above
    # Expects a string (str). The description acts as an instruction to the LLM telling it what to extract.
    # Expects a boolean (True/False) indicating whether the ticket bypasses AI handling and goes straight to a human agent.
    # Expects a string summarizing why the model chose the section and needs_human values (useful for debugging and audit logs).
    # Expects a string containing an immediate auto-reply in the customer's detected language if the ticket is escalated to a human.
    section: Section
    language: str = Field(description="Language of the latest customer messsage, e.g. English")
    needs_human: bool = Field(description="True when an always-escalate rule applies")
    reason: str = Field(description="One sentence explaining the classification")
    acknowledgement: str = Field(description="Short note to the customer, in their language, that a colleague replies")

#A nested sub-model used to extract structured diagnostic details when a customer reports a product defect.
class Issue(BaseModel):
    product: Literal["paddle-board", "shelving"]
    problem: Literal[
        "missing-accessory", "slow-leak", "seam-split",
        "missing-hardware", "damaged-panels", "damaged-frame", "wrong-finish",
    ]
    order_number: str | None = None
    days_since_delivery: int | None = None
    valve_checked: bool = Field(default=False, description="True when the valve check was done")
    part_numbers: list[str] = Field(
        default_factory=list, description="Part numbers of damaged panels, e.g. HP-S3-04"
    )
#Used by the main support agent LLM to draft a response and self-evaluate whether it is safe to send.
class AgentReply(BaseModel):
    # Forces the agent to choose between sending its drafted reply ("reply") or handing off to a human ("escalate").
    action: Literal["reply", "escalate"]
    # The actual email body written for the customer.
    reply: str = Field(description="The email to the customer, plain text")
    #Forces "Chain-of-Thought" grounding—the model must cite which documentation it relied on before finalizing its output.
    reasoning: str = Field(description="Which knowledge base entries you used, and why")
    #A guardrail flag. If False, downstream code can block the reply from sending so the AI doesn't hallucinate answers.
    enough_information: bool = Field(description="True when the knowledge base answers the question")
    #A safety/compliance guardrail. Because an LLM might not have API access to actually issue refunds or ship parts, downstream code can intercept replies where promises_an_action=True and route them to a human to fulfill.
    promises_an_action: bool = Field(
        description="True when the reply promises a refund, shipment, replacement, date, or call"
    )
    issue: Issue | None = Field(
        default=None, description="Fill in when the customer reports a problem with a product"
    )

# The final normalized output object produced by the pipeline after combining the classification, agent reply, and business rules.    
class Decision(BaseModel):
    # final verdict
    action: Literal["reply", "escalate"]
    section: str
    reply: str
    reason: str
    proposed_action: str | None = None