#!/usr/bin/env python3
"""Test script for agent client."""
import asyncio
import os
import sys

# Add app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))

from services.agent_client import AgentClient


async def test_kyc_agent():
    """Test KYC agent invocation."""
    print("Testing KYC Agent...")
    client = AgentClient()
    
    try:
        print("Invoking KYC agent...")
        chunks = []
        async for chunk in client.invoke_kyc_agent("John Doe", "123 Main St, Las Vegas, NV"):
            chunks.append(str(chunk))
            print(".", end="", flush=True)
        
        print("\n\nKYC Agent Response:")
        print("".join(chunks))
        return True
    except Exception as e:
        print(f"\nError: {e}")
        return False


async def test_property_research_agent():
    """Test property research agent invocation."""
    print("\n\nTesting Property Research Agent...")
    client = AgentClient()
    
    try:
        print("Invoking property research agent...")
        result = await client.invoke_property_research_agent("2928 Coast Line Ct, Las Vegas, NV 89117")
        
        print("\n\nProperty Research Agent Response:")
        print(result)
        return True
    except Exception as e:
        print(f"\nError: {e}")
        return False


async def main():
    """Run all tests."""
    print("Agent Client Test Suite")
    print("=" * 50)
    print(f"AWS Region: {os.getenv('AWS_REGION', 'us-east-1')}")
    print(f"KYC Agent ARN: {os.getenv('KYC_AGENT_ARN', 'NOT SET')}")
    print(f"Property Research Agent ARN: {os.getenv('PROPERTY_RESEARCH_AGENT_ARN', 'NOT SET')}")
    print("=" * 50)
    
    if not os.getenv("KYC_AGENT_ARN"):
        print("\nError: KYC_AGENT_ARN not set in environment")
        print("Please set environment variables from terraform outputs")
        return
    
    # Test KYC agent
    kyc_success = await test_kyc_agent()
    
    # Test property research agent
    property_success = await test_property_research_agent()
    
    print("\n\n" + "=" * 50)
    print("Test Results:")
    print(f"KYC Agent: {'✓ PASS' if kyc_success else '✗ FAIL'}")
    print(f"Property Research Agent: {'✓ PASS' if property_success else '✗ FAIL'}")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
