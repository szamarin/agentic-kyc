import argparse
import json
import sys
import time
import uuid

import boto3


def poll_for_result(client, arn, session_id, user_id, task_id, max_wait=300, poll_interval=5):
    """Poll the agent runtime until task completes or timeout."""
    start_time = time.time()
    
    while time.time() - start_time < max_wait:
        try:
            # Make request with task_id to check status
            response = client.invoke_agent_runtime(
                agentRuntimeArn=arn,
                runtimeSessionId=session_id,
                payload=json.dumps({"task_id": task_id}),
                qualifier="DEFAULT",
                runtimeUserId=user_id,
            )
            
            response_body = response["response"].read()
            result = json.loads(response_body)
            
            # Check if task is complete
            if result.get("status") in ["completed", "failed"]:
                return result
            
            print(f"Status: {result.get('status', 'BUSY')} - waiting {poll_interval}s...")
            time.sleep(poll_interval)
            
        except Exception as e:
            print(f"Polling error: {e}")
            time.sleep(poll_interval)
    
    return {"error": "Timeout waiting for task completion", "status": "timeout"}


def main():
    parser = argparse.ArgumentParser(description="Invoke Property Research Agent")
    parser.add_argument(
        "--arn",
        required=True,
        help="Property Research Agent Runtime ARN",
    )
    parser.add_argument("--region", default="us-east-1", help="AWS Region")
    parser.add_argument(
        "--address",
        default="2928 Coast Line Ct, Las Vegas, NV 89117",
        help="Property address to research",
    )
    parser.add_argument(
        "--bucket",
        help="S3 bucket name for storing artifacts (optional, uses env default)",
    )
    parser.add_argument("--session-id", help="Session ID (must be 33+ chars)")
    parser.add_argument(
        "--user-id", default="user-123", help="User ID to propagate as header"
    )
    parser.add_argument(
        "--max-wait", type=int, default=300, help="Maximum wait time in seconds"
    )

    args = parser.parse_args()

    session_id = args.session_id or f"session-{uuid.uuid4()}-{uuid.uuid4()}"

    print(f"Using Session ID: {session_id}")
    if args.user_id:
        print(f"Using User ID: {args.user_id}")
    print(f"Researching property: {args.address}")
    print(f"Invoking Property Research Agent: {args.arn}")

    try:
        agent_core_client = boto3.client("bedrock-agentcore", region_name=args.region)

        handler = None
        if args.user_id:
            event_system = agent_core_client.meta.events
            EVENT_NAME = "before-sign.bedrock-agentcore.InvokeAgentRuntime"
            CUSTOM_HEADER_NAME = "X-Amzn-Bedrock-AgentCore-Runtime-Custom-UserId"

            def add_custom_runtime_header(request, **kwargs):
                request.headers.add_header(CUSTOM_HEADER_NAME, args.user_id)

            handler = event_system.register_first(EVENT_NAME, add_custom_runtime_header)

        payload_dict = {"address": args.address}
        if args.bucket:
            payload_dict["bucket_name"] = args.bucket
        
        payload = json.dumps(payload_dict)

        # Initial request to start the task
        response = agent_core_client.invoke_agent_runtime(
            agentRuntimeArn=args.arn,
            runtimeSessionId=session_id,
            payload=payload,
            qualifier="DEFAULT",
            runtimeUserId=args.user_id,
        )

        response_body = response["response"].read()
        initial_result = json.loads(response_body)
        
        print("\nInitial Response:")
        print(json.dumps(initial_result, indent=2))
        
        # If task is BUSY, poll for completion
        if initial_result.get("status") == "BUSY":
            task_id = initial_result.get("task_id")
            print(f"\nTask started (ID: {task_id}). Polling for completion (max {args.max_wait}s)...")
            final_result = poll_for_result(
                agent_core_client, args.arn, session_id, args.user_id, task_id,
                max_wait=args.max_wait, poll_interval=5
            )
            
            print("\nFinal Result:")
            print(json.dumps(final_result, indent=2))
        
        if handler:
            agent_core_client.meta.events.unregister(
                "before-sign.bedrock-agentcore.InvokeAgentRuntime", handler
            )

    except Exception as e:
        print(f"\nError invoking agent: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
