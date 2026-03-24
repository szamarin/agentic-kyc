#!/usr/bin/env python3
"""CLI helper to execute shell commands on an AgentCore Runtime session."""

import argparse
import re
import sys
import boto3


def main():
    parser = argparse.ArgumentParser(description="Execute a shell command on an AgentCore Runtime session")
    parser.add_argument("--arn", required=True, help="Agent runtime ARN")
    parser.add_argument("--session", required=True, help="Runtime session ID")
    parser.add_argument("--cmd", required=True, help="Shell command to run")
    parser.add_argument("--timeout", type=int, default=60, help="Command timeout in seconds (default: 60)")
    parser.add_argument("--region", default=None, help="AWS region (inferred from ARN if not provided)")
    args = parser.parse_args()

    # Extract region from ARN if not explicitly provided
    region = args.region
    if not region:
        match = re.match(r"arn:aws[^:]*:bedrock-agentcore:([^:]+):", args.arn)
        if not match:
            print("Error: could not infer region from ARN. Use --region.", file=sys.stderr)
            sys.exit(1)
        region = match.group(1)

    client = boto3.client("bedrock-agentcore", region_name=region)

    response = client.invoke_agent_runtime_command(
        agentRuntimeArn=args.arn,
        runtimeSessionId=args.session,
        qualifier="DEFAULT",
        contentType="application/json",
        accept="application/vnd.amazon.eventstream",
        body={"command": f"/bin/bash -c {args.cmd!r}", "timeout": args.timeout},
    )

    exit_code = 1
    for event in response.get("stream", []):
        chunk = event.get("chunk", {})
        if "contentDelta" in chunk:
            delta = chunk["contentDelta"]
            if delta.get("stdout"):
                print(delta["stdout"], end="", flush=True)
            if delta.get("stderr"):
                print(delta["stderr"], end="", flush=True, file=sys.stderr)
        elif "contentStop" in chunk:
            stop = chunk["contentStop"]
            exit_code = stop.get("exitCode", 0)
            status = stop.get("status", "")
            if status == "TIMED_OUT":
                print(f"\n[TIMED OUT after {args.timeout}s]", file=sys.stderr)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
