import json
import os
import sys

import boto3
import requests


def get_cognito_token():
    """Get M2M token from Cognito"""
    secrets_client = boto3.client("secretsmanager", region_name="us-east-1")
    
    secret_name = os.getenv("SECRET_NAME", "mcp-client-creds-jbhqmdne")
    secret = secrets_client.get_secret_value(SecretId=secret_name)
    creds = json.loads(secret["SecretString"])
    
    response = requests.post(
        creds["token_url"],
        auth=(creds["client_id"], creds["client_secret"]),
        data={"grant_type": "client_credentials", "scope": creds["scope"]},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    if response.status_code != 200:
        print(f"Token request failed: {response.status_code}")
        print(response.text)
        sys.exit(1)
    
    return response.json()["access_token"]


def test_mcp_endpoint():
    mcp_url = os.getenv("MCP_URL")
    if not mcp_url:
        print("ERROR: MCP_URL not set")
        sys.exit(1)
    
    print(f"Testing MCP endpoint: {mcp_url}\n")
    
    # Get token
    print("Getting Cognito token...")
    token = get_cognito_token()
    print(f"Token: {token[:30]}...\n")
    
    # Test 1: OPTIONS request
    print("Test 1: OPTIONS request")
    resp = requests.options(mcp_url, headers={"Authorization": f"Bearer {token}"})
    print(f"Status: {resp.status_code}")
    print(f"Headers: {dict(resp.headers)}\n")
    
    # Test 2: POST with MCP initialize message
    print("Test 2: POST MCP initialize with correct headers")
    mcp_init = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test-client", "version": "1.0.0"}
        }
    }
    
    resp = requests.post(
        mcp_url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        },
        json=mcp_init,
        stream=True
    )
    
    print(f"Status: {resp.status_code}")
    print(f"Content-Type: {resp.headers.get('content-type')}")
    
    if resp.status_code == 200:
        print("\nSSE Stream:")
        for i, line in enumerate(resp.iter_lines(decode_unicode=True)):
            if line:
                print(f"  {line}")
            if i > 20:
                print("  ... (truncated)")
                break
    else:
        print(f"Response: {resp.text[:500]}")


if __name__ == "__main__":
    test_mcp_endpoint()
