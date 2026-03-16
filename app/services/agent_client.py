import json
import os
import time
import uuid
from typing import AsyncIterator, Dict, List

import boto3


class AgentClient:
    def __init__(self, region: str = None):
        self.region = region or os.getenv("AWS_REGION", "us-east-1")
        self._client = None
        
    @property
    def client(self):
        """Lazy-initialize boto3 client."""
        if self._client is None:
            self._client = boto3.client("bedrock-agentcore", region_name=self.region)
        return self._client
    
    @property
    def kyc_agent_arn(self):
        return os.getenv("KYC_AGENT_ARN")
    
    @property
    def doc_extraction_agent_arn(self):
        return os.getenv("DOC_EXTRACTION_AGENT_ARN")
    
    @property
    def property_research_agent_arn(self):
        return os.getenv("PROPERTY_RESEARCH_AGENT_ARN")
    
    @property
    def consolidation_agent_arn(self):
        return os.getenv("CONSOLIDATION_AGENT_ARN")
    
    @property
    def s3_bucket(self):
        return os.getenv("S3_BUCKET_NAME")

    def _add_user_header(self, user_id: str):
        """Register event handler to add custom user ID header after signing."""
        event_system = self.client.meta.events
        event_name = "before-call.bedrock-agentcore.InvokeAgentRuntime"
        header_name = "X-Amzn-Bedrock-AgentCore-Runtime-Custom-UserId"
        
        def add_header(**kwargs):
            if 'event' in kwargs:
                kwargs['event']['headers'][header_name] = user_id
        
        return event_system.register_first(event_name, add_header)

    async def invoke_kyc_agent(self, applicant_name: str, work_address: str, user_id: str = "user-123") -> AsyncIterator[str]:
        """Invoke KYC agent and get text response."""
        session_id = f"session-{uuid.uuid4()}-{uuid.uuid4()}"
        handler = self._add_user_header(user_id)
        
        try:
            payload = json.dumps({
                "input": f"Gather information about applicant {applicant_name} who works at {work_address}"
            })
            
            response = self.client.invoke_agent_runtime(
                agentRuntimeArn=self.kyc_agent_arn,
                runtimeSessionId=session_id,
                payload=payload,
                qualifier="DEFAULT",
                runtimeUserId=user_id,
            )
            
            # Check if streaming or regular response
            if "text/event-stream" in response.get("contentType", ""):
                for line in response["response"].iter_lines(chunk_size=1):
                    if line:
                        line = line.decode("utf-8")
                        if line.startswith("data: "):
                            data = line[6:].strip()
                            try:
                                parsed = json.loads(data)
                                yield parsed
                            except json.JSONDecodeError:
                                yield data
            else:
                # Non-streaming response
                response_body = response["response"].read()
                result = json.loads(response_body)
                # Extract text from response - handle both string and dict
                if isinstance(result, dict):
                    # Try common keys for text content
                    text = result.get('text') or result.get('output') or result.get('response') or str(result)
                else:
                    text = str(result)
                yield text
        finally:
            self.client.meta.events.unregister(
                "before-call.bedrock-agentcore.InvokeAgentRuntime", handler
            )

    async def invoke_doc_extraction_agent(self, image_b64: str, user_id: str = "user-123") -> Dict:
        """Invoke document extraction agent with base64 image."""
        session_id = f"session-{uuid.uuid4()}-{uuid.uuid4()}"
        handler = self._add_user_header(user_id)
        
        try:
            payload = json.dumps({"image": image_b64})
            
            response = self.client.invoke_agent_runtime(
                agentRuntimeArn=self.doc_extraction_agent_arn,
                runtimeSessionId=session_id,
                payload=payload,
                qualifier="DEFAULT",
                runtimeUserId=user_id,
            )
            
            response_body = response["response"].read()
            return json.loads(response_body)
        finally:
            self.client.meta.events.unregister(
                "before-call.bedrock-agentcore.InvokeAgentRuntime", handler
            )

    async def invoke_property_research_agent(self, address: str, user_id: str = "user-123", max_wait: int = 300) -> Dict:
        """Invoke property research agent and poll for completion."""
        session_id = f"session-{uuid.uuid4()}-{uuid.uuid4()}"
        handler = self._add_user_header(user_id)
        
        try:
            payload = json.dumps({
                "address": address,
                "bucket_name": self.s3_bucket
            })
            
            # Start task
            response = self.client.invoke_agent_runtime(
                agentRuntimeArn=self.property_research_agent_arn,
                runtimeSessionId=session_id,
                payload=payload,
                qualifier="DEFAULT",
                runtimeUserId=user_id,
            )
            
            response_body = response["response"].read()
            initial_result = json.loads(response_body)
            
            # Poll for completion if BUSY
            if initial_result.get("status") == "BUSY":
                task_id = initial_result.get("task_id")
                start_time = time.time()
                
                while time.time() - start_time < max_wait:
                    await self._async_sleep(5)
                    
                    poll_response = self.client.invoke_agent_runtime(
                        agentRuntimeArn=self.property_research_agent_arn,
                        runtimeSessionId=session_id,
                        payload=json.dumps({"task_id": task_id}),
                        qualifier="DEFAULT",
                        runtimeUserId=user_id,
                    )
                    
                    poll_body = poll_response["response"].read()
                    result = json.loads(poll_body)
                    
                    if result.get("status") in ["completed", "failed"]:
                        return result
                
                return {"error": "Timeout waiting for task completion", "status": "timeout"}
            
            return initial_result
        finally:
            self.client.meta.events.unregister(
                "before-call.bedrock-agentcore.InvokeAgentRuntime", handler
            )

    async def _async_sleep(self, seconds: int):
        """Async sleep helper."""
        import asyncio
        await asyncio.sleep(seconds)

    async def invoke_consolidation_agent(self, kyc_data: str, doc_data: str, property_data: str, user_id: str = "user-123") -> Dict:
        """Invoke consolidation agent with all gathered data."""
        session_id = f"session-{uuid.uuid4()}-{uuid.uuid4()}"
        handler = self._add_user_header(user_id)
        
        try:
            payload = json.dumps({
                "kyc_data": kyc_data,
                "doc_data": doc_data,
                "property_data": property_data
            })
            
            response = self.client.invoke_agent_runtime(
                agentRuntimeArn=self.consolidation_agent_arn,
                runtimeSessionId=session_id,
                payload=payload,
                qualifier="DEFAULT",
                runtimeUserId=user_id,
            )
            
            response_body = response["response"].read()
            result = json.loads(response_body)
            return result
        finally:
            self.client.meta.events.unregister(
                "before-call.bedrock-agentcore.InvokeAgentRuntime", handler
            )
