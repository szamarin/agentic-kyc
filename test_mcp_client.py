import asyncio
import json
import os
import sys

import boto3
from mcp.client.streamable_http import streamablehttp_client
from strands.tools.mcp import MCPClient

# Get token from Cognito
def get_cognito_token():
    """Get M2M token from Cognito using client credentials flow"""
    secrets_client = boto3.client("secretsmanager", region_name="us-east-1")
    
    # Get credentials from secrets manager
    secret_arn = os.getenv("SECRET_ARN")
    if not secret_arn:
        print("ERROR: SECRET_ARN environment variable not set")
        sys.exit(1)
    
    secret = secrets_client.get_secret_value(SecretId=secret_arn)
    creds = json.loads(secret["SecretString"])
    
    # Get token from Cognito
    import requests
    from requests.auth import HTTPBasicAuth
    
    response = requests.post(
        creds["token_url"],
        auth=HTTPBasicAuth(creds["client_id"], creds["client_secret"]),
        data={
            "grant_type": "client_credentials",
            "scope": creds["scope"]
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    if response.status_code != 200:
        print(f"ERROR: Failed to get token: {response.status_code}")
        print(response.text)
        sys.exit(1)
    
    token_data = response.json()
    return token_data["access_token"]


async def test_mcp_connection():
    """Test MCP connection to kyc_tools runtime"""
    
    mcp_url = os.getenv("MCP_URL")
    if not mcp_url:
        print("ERROR: MCP_URL environment variable not set")
        sys.exit(1)
    
    print(f"Testing MCP connection to: {mcp_url}")
    
    # Get OAuth2 token
    print("Getting OAuth2 token from Cognito...")
    token = get_cognito_token()
    print(f"Token obtained (first 20 chars): {token[:20]}...")
    
    # Create MCP client
    print("\nInitializing MCP client...")
    mcp_client = MCPClient(
        lambda: streamablehttp_client(
            mcp_url, 
            headers={"Authorization": f"Bearer {token}"}
        )
    )
    
    try:
        with mcp_client:
            print("MCP client connected successfully!")
            
            # List available tools
            print("\nListing available tools...")
            tools = mcp_client.list_tools_sync()
            print(f"Found {len(tools)} tools:")
            for tool in tools:
                print(f"  - {tool.name}: {tool.description}")
            
            return True
    except Exception as e:
        print(f"\nERROR: MCP client initialization failed")
        print(f"Exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=== MCP Client Test ===\n")
    
    # Check required env vars
    required_vars = ["MCP_URL", "SECRET_ARN"]
    missing = [v for v in required_vars if not os.getenv(v)]
    if missing:
        print(f"ERROR: Missing required environment variables: {', '.join(missing)}")
        print("\nUsage:")
        print("  export MCP_URL='https://bedrock-agentcore.us-east-1.amazonaws.com/runtimes/...'")
        print("  export SECRET_ARN='arn:aws:secretsmanager:...'")
        print("  python test_mcp_client.py")
        sys.exit(1)
    
    success = asyncio.run(test_mcp_connection())
    sys.exit(0 if success else 1)
