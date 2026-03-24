use pulldown_cmark::{html, Options, Parser};
use serde_json::Value;

fn html_escape(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
}

pub fn md_to_html(text: &str) -> String {
    let mut opts = Options::empty();
    opts.insert(Options::ENABLE_TABLES);
    let parser = Parser::new_ext(text, opts);
    let mut out = String::new();
    html::push_html(&mut out, parser);
    // Wrap tables in a scrollable container
    out.replace("<table>", "<div class=\"table-wrap\"><table>")
        .replace("</table>", "</table></div>")
}

pub async fn format_agent_output(
    agent_name: &str,
    data: &Value,
    s3_client: &aws_sdk_s3::Client,
) -> String {
    match agent_name {
        "kyc_agent" | "consolidation_agent" => {
            let text = match data {
                Value::String(s) => s.clone(),
                Value::Object(m) => m
                    .get("analysis")
                    .or_else(|| m.get("text"))
                    .or_else(|| m.get("output"))
                    .or_else(|| m.get("response"))
                    .and_then(|v| v.as_str())
                    .map(|s| s.to_string())
                    .unwrap_or_else(|| data.to_string()),
                _ => data.to_string(),
            };
            let html = md_to_html(&text);
            format!(
                r#"<div class="markdown-output max-h-96 overflow-y-auto p-4 bg-base-200 rounded-lg border border-base-300">{html}</div>"#
            )
        }
        "doc_extraction_agent" => format_doc_extraction(data),
        "property_research_agent" => format_property_research(data, s3_client).await,
        _ => format!(
            "<pre>{}</pre>",
            serde_json::to_string_pretty(data).unwrap_or_default()
        ),
    }
}

fn format_doc_extraction(data: &Value) -> String {
    let empty = vec![];
    let extractions = data
        .get("extractions")
        .and_then(|v| v.as_array())
        .unwrap_or(&empty);

    if extractions.is_empty() {
        return "<p>No documents processed.</p>".to_string();
    }

    let mut html = String::new();
    for (i, extraction) in extractions.iter().enumerate() {
        let doc_type = extraction
            .get("document_type")
            .and_then(|v| v.as_str())
            .unwrap_or("Unknown");
        html.push_str(&format!(
            "<h4 class='text-lg font-semibold mb-3 text-primary'>Document {}: {doc_type}</h4>",
            i + 1
        ));
        if let Some(extracted) = extraction.get("extracted_data").and_then(|v| v.as_object()) {
            html.push_str(
                "<div class='overflow-x-auto'><table class='table table-zebra w-full'><tbody>",
            );
            for (k, v) in extracted {
                let label = k.replace('_', " ");
                let mut display_value = v.to_string();

                // Attempt to format date objects {"day": X, "month": Y, "year": Z}
                if let Some(obj) = v.as_object() {
                    if let (Some(m), Some(d), Some(y)) = (
                        obj.get("month").and_then(|m| m.as_u64()),
                        obj.get("day").and_then(|d| d.as_u64()),
                        obj.get("year").and_then(|y| y.as_u64()),
                    ) {
                        display_value = format!("{:02}/{:02}/{}", m, d, y);
                    }
                }

                html.push_str(&format!(
                    "<tr><td class='font-semibold w-1/3 bg-base-200 whitespace-nowrap'>{label}</td><td class='font-mono'>{display_value}</td></tr>"
                ));
            }
            html.push_str("</tbody></table></div>");
        } else {
            html.push_str("<p class='text-base-content/60'>No data extracted.</p>");
        }
        if i + 1 < extractions.len() {
            html.push_str("<div class='divider my-6'></div>");
        }
    }
    html
}

use base64::Engine as _;

async fn fetch_s3_base64(s3: &aws_sdk_s3::Client, uri: &str) -> Option<String> {
    let path = uri.strip_prefix("s3://")?;
    let (bucket, key) = path.split_once('/')?;
    let resp = s3.get_object().bucket(bucket).key(key).send().await.ok()?;
    let bytes = resp.body.collect().await.ok()?.into_bytes();
    Some(base64::engine::general_purpose::STANDARD.encode(&bytes))
}

async fn format_property_research(data: &Value, s3: &aws_sdk_s3::Client) -> String {
    if let Some(err) = data.get("error").and_then(|v| v.as_str()) {
        return format!("<div class='alert alert-error'><span>{err}</span></div>");
    }
    let mut html = String::new();
    if let Some(info) = data.get("property_info").and_then(|v| v.as_object()) {
        html.push_str(
            "<div class='overflow-x-auto'><table class='table table-zebra w-full'><tbody>",
        );
        for (k, v) in info {
            let label = k.replace('_', " ");
            html.push_str(&format!(
                "<tr><td class='font-semibold w-1/3 bg-base-200 whitespace-nowrap'>{label}</td><td class='font-mono'>{v}</td></tr>"
            ));
        }
        html.push_str("</tbody></table></div>");
    }
    if let Some(replay_url) = data
        .get("replay_url")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty())
    {
        if let Some(b64) = fetch_s3_base64(s3, replay_url).await {
            html.push_str(&format!(
                r#"<div class='mt-6'>
                    <h4 class='text-base font-semibold mb-2'>🎬 Browser Replay</h4>
                    <details class='collapse collapse-arrow bg-base-200 border border-base-300'>
                        <summary class='collapse-title text-sm font-medium'>Show replay</summary>
                        <div class='collapse-content'>
                            <img src='data:image/gif;base64,{b64}' alt='Browser replay' class='w-full rounded-lg mt-2' />
                        </div>
                    </details>
                </div>"#
            ));
        }
    }
    if let Some(code) = data
        .get("code_content")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty())
    {
        html.push_str(&format!(
            r#"<div class='mt-4'>
                <h4 class='text-base font-semibold mb-2'>💻 Executed Code</h4>
                <details class='collapse collapse-arrow bg-base-200 border border-base-300'>
                    <summary class='collapse-title text-sm font-medium'>Show code snippets</summary>
                    <div class='collapse-content'>
                        <pre class='text-xs overflow-x-auto mt-2 p-3 bg-base-300 rounded'><code>{}</code></pre>
                    </div>
                </details>
            </div>"#,
            html_escape(code)
        ));
    }
    html
}
