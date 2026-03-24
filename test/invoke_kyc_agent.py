import argparse
import json
import sys
import uuid

import boto3


def main():
    parser = argparse.ArgumentParser(description="Invoke KYC Agent Runtime")
    parser.add_argument(
        "--arn",
        default="arn:aws:bedrock-agentcore:us-east-1:152804913371:runtime/kyc_agent_jbhqmdne-1UHJ9xDtTK",
        help="KYC Agent Runtime ARN",
    )
    parser.add_argument("--region", default="us-east-1", help="AWS Region")
    parser.add_argument(
        "--input",
        default="Gather information about applicant William Mcgee",
        help="Input prompt for KYC research",
    )
    parser.add_argument("--session-id", help="Session ID (must be 33+ chars)")
    parser.add_argument(
        "--user-id", default="user-123", help="User ID to propagate as header"
    )

    args = parser.parse_args()

    session_id = args.session_id or f"session-{uuid.uuid4()}-{uuid.uuid4()}"

    print(f"Using Session ID: {session_id}")
    if args.user_id:
        print(f"Using User ID: {args.user_id}")
    print(f"Invoking KYC Agent: {args.arn}")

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

        payload = json.dumps({"input": args.input})

        response = agent_core_client.invoke_agent_runtime(
            agentRuntimeArn=args.arn,
            runtimeSessionId=session_id,
            payload=payload,
            qualifier="DEFAULT",
            runtimeUserId=args.user_id,
        )

        if handler:
            agent_core_client.meta.events.unregister(
                "before-sign.bedrock-agentcore.InvokeAgentRuntime", handler
            )

        print("\nKYC Agent Response:")

        if "text/event-stream" in response.get("contentType", ""):
            for line in response["response"].iter_lines(chunk_size=1):
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data = line[6:].strip()
                        try:
                            # Parse JSON to remove extra quotes
                            parsed = json.loads(data)
                            print(parsed, end="", flush=True)
                        except json.JSONDecodeError:
                            print(data, end="", flush=True)
            print()  # Final newline
        else:
            response_body = response["response"].read()
            try:
                response_data = json.loads(response_body)
                print(json.dumps(response_data, indent=2))
            except json.JSONDecodeError:
                print(response_body.decode("utf-8"))

    except Exception as e:
        print(f"\nError invoking agent: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
