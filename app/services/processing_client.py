import asyncio
from typing import AsyncIterator, List

from app.models.schemas import AgentResult, AgentStatus, ProcessingStage
from app.services.agent_client import AgentClient
from app.services.pdf_processor import extract_pages_as_images
from app.services.report_formatter import format_agent_output


class ProcessingServiceClient:
    def __init__(self):
        self.agent_client = AgentClient()

    async def stream_results(
        self,
        applicant_name: str,
        work_address: str,
        property_address: str,
        file_data: List[dict],
    ) -> AsyncIterator[ProcessingStage]:
        """Run all three agents in parallel and stream results as they complete."""
        
        # Track agent results
        results = {
            "consolidation_agent": AgentResult(agent_name="consolidation_agent", title="Final Analysis & Recommendation", status=AgentStatus.pending),
            "kyc_agent": AgentResult(agent_name="kyc_agent", title="Customer Background Report", status=AgentStatus.pending),
            "doc_extraction_agent": AgentResult(agent_name="doc_extraction_agent", title="Document Extraction Results", status=AgentStatus.pending),
            "property_research_agent": AgentResult(agent_name="property_research_agent", title="Property Report", status=AgentStatus.pending),
        }
        
        # Yield placeholder for consolidation agent first
        yield ProcessingStage(
            stage="consolidation_agent",
            title=results["consolidation_agent"].title,
            markdown='<div class="flex items-center gap-3"><span class="loading loading-spinner loading-md"></span><span>Waiting for data collection...</span></div>',
            progress=5
        )
        
        # Yield placeholders for data collection agents
        for agent_name in ["kyc_agent", "doc_extraction_agent", "property_research_agent"]:
            yield ProcessingStage(
                stage=agent_name,
                title=results[agent_name].title,
                markdown='<div class="flex items-center gap-3"><span class="loading loading-spinner loading-md"></span><span>Processing...</span></div>',
                progress=10
            )
        
        # Create tasks for parallel execution
        tasks = {
            "kyc_agent": asyncio.create_task(self._run_kyc_agent(applicant_name, work_address, results)),
            "doc_extraction_agent": asyncio.create_task(self._run_doc_extraction(file_data, results)),
            "property_research_agent": asyncio.create_task(self._run_property_research(property_address, results)),
        }
        
        # Stream results as each agent completes
        completed = set()
        while len(completed) < len(tasks):
            await asyncio.sleep(0.5)
            
            for agent_name, result in results.items():
                if agent_name == "consolidation_agent":
                    continue
                if agent_name not in completed and result.status in [AgentStatus.complete, AgentStatus.error]:
                    completed.add(agent_name)
                    
                    if result.status == AgentStatus.complete:
                        html = format_agent_output(agent_name, result.data or result.text)
                        yield ProcessingStage(
                            stage=agent_name,
                            title=result.title,
                            markdown=html,
                            progress=20 + len(completed) * 20
                        )
                    elif result.status == AgentStatus.error:
                        yield ProcessingStage(
                            stage=agent_name,
                            title=result.title,
                            markdown=f"<div class='alert alert-error'><span>Error: {result.error_message}</span></div>",
                            progress=20 + len(completed) * 20
                        )
        
        # All data collected, now run consolidation agent
        await self._run_consolidation_agent(results)
        
        # Yield consolidation result
        if results["consolidation_agent"].status == AgentStatus.complete:
            html = format_agent_output("consolidation_agent", results["consolidation_agent"].data)
            yield ProcessingStage(
                stage="consolidation_agent",
                title=results["consolidation_agent"].title,
                markdown=html,
                progress=100
            )
        elif results["consolidation_agent"].status == AgentStatus.error:
            yield ProcessingStage(
                stage="consolidation_agent",
                title=results["consolidation_agent"].title,
                markdown=f"<div class='alert alert-error'><span>Error: {results['consolidation_agent'].error_message}</span></div>",
                progress=100
            )

    async def _run_kyc_agent(self, applicant_name: str, work_address: str, results: dict):
        """Run KYC agent and update results."""
        results["kyc_agent"].status = AgentStatus.running
        
        try:
            text_chunks = []
            async for chunk in self.agent_client.invoke_kyc_agent(applicant_name, work_address):
                text_chunks.append(str(chunk))
            
            results["kyc_agent"].text = "".join(text_chunks)
            results["kyc_agent"].status = AgentStatus.complete
        except Exception as e:
            results["kyc_agent"].status = AgentStatus.error
            results["kyc_agent"].error_message = str(e)

    async def _run_doc_extraction(self, file_data: List[dict], results: dict):
        """Run document extraction agent and update results."""
        results["doc_extraction_agent"].status = AgentStatus.running
        
        try:
            all_extractions = []
            
            for file_info in file_data:
                file_bytes = file_info["content"]
                filename = file_info["filename"]
                
                # Extract pages from PDF
                if filename.lower().endswith(".pdf"):
                    pages = extract_pages_as_images(file_bytes)
                    for page_b64 in pages:
                        extraction = await self.agent_client.invoke_doc_extraction_agent(page_b64)
                        all_extractions.append(extraction)
            
            results["doc_extraction_agent"].data = {"extractions": all_extractions}
            results["doc_extraction_agent"].status = AgentStatus.complete
        except Exception as e:
            results["doc_extraction_agent"].status = AgentStatus.error
            results["doc_extraction_agent"].error_message = str(e)

    async def _run_property_research(self, property_address: str, results: dict):
        """Run property research agent and update results."""
        results["property_research_agent"].status = AgentStatus.running
        
        try:
            result = await self.agent_client.invoke_property_research_agent(property_address)
            results["property_research_agent"].data = result
            results["property_research_agent"].status = AgentStatus.complete
        except Exception as e:
            results["property_research_agent"].status = AgentStatus.error
            results["property_research_agent"].error_message = str(e)

    async def _run_consolidation_agent(self, results: dict):
        """Run consolidation agent with all collected data."""
        results["consolidation_agent"].status = AgentStatus.running
        
        try:
            # Extract text/data from each agent
            kyc_data = results["kyc_agent"].text or str(results["kyc_agent"].data) if results["kyc_agent"].status == AgentStatus.complete else "No data available"
            doc_data = str(results["doc_extraction_agent"].data) if results["doc_extraction_agent"].status == AgentStatus.complete else "No data available"
            property_data = str(results["property_research_agent"].data) if results["property_research_agent"].status == AgentStatus.complete else "No data available"
            
            result = await self.agent_client.invoke_consolidation_agent(kyc_data, doc_data, property_data)
            results["consolidation_agent"].data = result
            results["consolidation_agent"].status = AgentStatus.complete
        except Exception as e:
            results["consolidation_agent"].status = AgentStatus.error
            results["consolidation_agent"].error_message = str(e)

