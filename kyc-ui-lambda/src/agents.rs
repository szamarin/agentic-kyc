use aws_sdk_bedrockagentcore::{primitives::Blob, Client};
use serde_json::{json, Value};
use uuid::Uuid;

fn session_id() -> String {
    format!("session-{}", Uuid::new_v4())
}

async fn invoke(
    client: &Client,
    arn: &str,
    payload: Value,
) -> Result<Value, Box<dyn std::error::Error + Send + Sync>> {
    let resp = client
        .invoke_agent_runtime()
        .agent_runtime_arn(arn)
        .runtime_session_id(session_id())
        .runtime_user_id("user-123")
        .qualifier("DEFAULT")
        .content_type("application/json")
        .payload(Blob::new(serde_json::to_vec(&payload)?))
        .send()
        .await?;

    let bytes = resp.response.collect().await?.into_bytes();
    let val: Value = serde_json::from_slice(&bytes).unwrap_or(Value::String(
        String::from_utf8_lossy(&bytes).to_string(),
    ));
    Ok(val)
}

pub async fn invoke_kyc(
    client: &Client,
    arn: &str,
    name: &str,
    work_address: &str,
) -> Result<Value, Box<dyn std::error::Error + Send + Sync>> {
    invoke(
        client,
        arn,
        json!({ "input": format!("Gather information about applicant {name} who works at {work_address}") }),
    )
    .await
}

pub async fn invoke_doc_extraction(
    client: &Client,
    arn: &str,
    image_b64: &str,
) -> Result<Value, Box<dyn std::error::Error + Send + Sync>> {
    invoke(client, arn, json!({ "image": image_b64 })).await
}

pub async fn invoke_property_research(
    client: &Client,
    arn: &str,
    address: &str,
    bucket: &str,
) -> Result<Value, Box<dyn std::error::Error + Send + Sync>> {
    let session = session_id();
    let payload = json!({ "address": address, "bucket_name": bucket });

    let resp = client
        .invoke_agent_runtime()
        .agent_runtime_arn(arn)
        .runtime_session_id(&session)
        .runtime_user_id("user-123")
        .qualifier("DEFAULT")
        .content_type("application/json")
        .payload(Blob::new(serde_json::to_vec(&payload)?))
        .send()
        .await?;

    let bytes = resp.response.collect().await?.into_bytes();
    let mut result: Value = serde_json::from_slice(&bytes).unwrap_or(Value::Null);

    // Poll if BUSY
    let max_wait = std::time::Duration::from_secs(300);
    let start = std::time::Instant::now();
    while result.get("status").and_then(|v| v.as_str()) == Some("BUSY") {
        if start.elapsed() > max_wait {
            return Ok(json!({ "error": "Timeout", "status": "timeout" }));
        }
        tokio::time::sleep(std::time::Duration::from_secs(5)).await;
        let task_id = result.get("task_id").cloned().unwrap_or(Value::Null);
        let poll_resp = client
            .invoke_agent_runtime()
            .agent_runtime_arn(arn)
            .runtime_session_id(&session)
            .runtime_user_id("user-123")
            .qualifier("DEFAULT")
            .content_type("application/json")
            .payload(Blob::new(serde_json::to_vec(&json!({ "task_id": task_id }))?))
            .send()
            .await?;
        let poll_bytes = poll_resp.response.collect().await?.into_bytes();
        result = serde_json::from_slice(&poll_bytes).unwrap_or(Value::Null);
        if let Some(s) = result.get("status").and_then(|v| v.as_str()) {
            if s == "completed" || s == "failed" {
                break;
            }
        }
    }
    Ok(result)
}

pub async fn invoke_consolidation(
    client: &Client,
    arn: &str,
    kyc: &str,
    docs: &str,
    property: &str,
) -> Result<Value, Box<dyn std::error::Error + Send + Sync>> {
    invoke(
        client,
        arn,
        json!({ "kyc_data": kyc, "doc_data": docs, "property_data": property }),
    )
    .await
}
