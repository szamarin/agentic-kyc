import json
import markdown as md
from typing import Any, Dict


def format_agent_output(agent_name: str, data: Any) -> str:
    """Convert agent output to HTML."""
    if isinstance(data, str):
        if agent_name == "kyc_agent" or agent_name == "consolidation_agent":
            return _format_text(data)
        return f"<p>{data}</p>"
    
    if isinstance(data, dict):
        if agent_name == "kyc_agent" or agent_name == "consolidation_agent":
            # Check if it has 'analysis' key from consolidation agent
            if "analysis" in data:
                return _format_text(data["analysis"])
            return _format_text(data)
        elif agent_name == "doc_extraction_agent":
            return _format_doc_extraction(data)
        elif agent_name == "property_research_agent":
            return _format_property_research(data)
    
    return f"<pre>{json.dumps(data, indent=2)}</pre>"


def _format_value(key: str, value: Any) -> str:
    """Format a value for display, handling dates, currency, and other types."""
    # Handle date objects
    if isinstance(value, dict) and 'year' in value and 'month' in value and 'day' in value:
        return f"{value['month']:02d}/{value['day']:02d}/{value['year']}"
    
    # Handle currency fields
    currency_fields = ['wage', 'salary', 'income', 'amount', 'value', 'price', 'cost', 'tax', 'assessed', 'taxable']
    if isinstance(value, (int, float)) and any(field in key.lower() for field in currency_fields):
        return f"${value:,.2f}"
    
    # Handle regular numbers with commas
    if isinstance(value, (int, float)) and value > 999:
        return f"{value:,.0f}"
    
    return str(value)


def _format_text(data: Any) -> str:
    """Format text output, converting markdown to HTML."""
    text = data if isinstance(data, str) else str(data)
    html_content = md.markdown(text, extensions=['tables', 'nl2br'])
    return f'<div class="prose prose-sm max-w-none max-h-96 overflow-y-auto p-4 bg-base-200 rounded-lg border border-base-300">{html_content}</div>'


def _format_doc_extraction(data: Dict) -> str:
    """Format document extraction output as HTML."""
    html = []
    
    extractions = data.get("extractions", [])
    if not extractions:
        return "<p>No documents processed.</p>"
    
    for idx, extraction in enumerate(extractions, 1):
        doc_type = extraction.get("document_type", "Unknown")
        html.append(f"<h4 class='text-lg font-semibold mb-3 text-primary'>Document {idx}: {doc_type}</h4>")
        
        extracted = extraction.get("extracted_data")
        if extracted:
            html.append("<div class='overflow-x-auto'><table class='table table-zebra w-full'>")
            html.append("<tbody>")
            for key, value in extracted.items():
                formatted_value = _format_value(key, value)
                html.append(f"<tr><td class='font-semibold w-1/3 bg-base-200'>{key.replace('_', ' ').title()}</td><td class='font-mono'>{formatted_value}</td></tr>")
            html.append("</tbody>")
            html.append("</table></div>")
        else:
            html.append("<p class='text-base-content/60'>No data extracted from this document.</p>")
        
        if idx < len(extractions):
            html.append("<div class='divider my-6'></div>")
    
    return "".join(html)


def _format_property_research(data: Dict) -> str:
    """Format property research output as HTML."""
    html = []
    
    if "error" in data:
        return f"<div class='alert alert-error'><span>{data['error']}</span></div>"
    
    property_info = data.get("property_info", {})
    if property_info:
        html.append("<div class='overflow-x-auto'><table class='table table-zebra w-full'>")
        html.append("<tbody>")
        for key, value in property_info.items():
            formatted_value = _format_value(key, value)
            html.append(f"<tr><td class='font-semibold w-1/3 bg-base-200'>{key.replace('_', ' ').title()}</td><td class='font-mono'>{formatted_value}</td></tr>")
        html.append("</tbody>")
        html.append("</table></div>")
    
    if data.get("replay_url"):
        html.append(f"<div class='mt-4'><a href='{data['replay_url']}' target='_blank' class='btn btn-outline btn-sm'>📹 View Browser Replay</a></div>")
    
    if data.get("code_url"):
        html.append(f"<div class='mt-2'><a href='{data['code_url']}' target='_blank' class='btn btn-outline btn-sm'>💻 View Executed Code</a></div>")
    
    return "".join(html)
