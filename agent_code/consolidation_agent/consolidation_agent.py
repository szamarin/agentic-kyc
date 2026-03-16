import os

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel

CONSOLIDATION_AGENT_PROMPT = """You are a mortgage application consolidation agent. Your job is to analyze all the gathered information about a mortgage applicant and provide a final recommendation.

You will receive:
1. Customer background information (credit score, employment, debt-to-income ratio, liens)
2. Document extraction results (ID verification, W2, bank statements)
3. Property research data (property details, assessed value, taxes)

Provide a comprehensive analysis with:
1. **Executive Summary** - Brief overview of the application
2. **Risk Assessment** - Overall risk level (Low/Medium/High) with justification
3. **Key Findings** - Most important positive and negative factors
4. **Recommendation** - Clear approve/deny/conditional approval decision
5. **Conditions** (if applicable) - What needs to be addressed before approval

Be concise but thorough. Use markdown formatting for clarity.
"""

APP = BedrockAgentCoreApp()


@APP.entrypoint
async def consolidate_analysis(payload: dict[str, str]):
    model = BedrockModel(
        model_id=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
        temperature=0.0,
    )
    
    agent = Agent(model=model, system_prompt=CONSOLIDATION_AGENT_PROMPT)
    
    # Extract data from payload
    kyc_data = payload.get("kyc_data", "")
    doc_data = payload.get("doc_data", "")
    property_data = payload.get("property_data", "")
    
    # Build consolidated input
    input_text = f"""Analyze the following mortgage application data and provide your recommendation:

## Customer Background (KYC)
{kyc_data}

## Document Verification
{doc_data}

## Property Information
{property_data}

Provide your comprehensive analysis and recommendation."""
    
    response = agent(input_text)
    return {"analysis": str(response)}


if __name__ == "__main__":
    APP.run()
