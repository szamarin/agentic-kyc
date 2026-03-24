use aws_sdk_bedrockagentcore::Client;
use serde_json::Value;
use std::sync::Arc;

use crate::{
    agents,
    formatter::format_agent_output,
    models::ProcessingStage,
    state::StateManager,
};

pub struct Config {
    pub kyc_arn: String,
    pub doc_arn: String,
    pub property_arn: String,
    pub consolidation_arn: String,
    pub s3_bucket: String,
}

fn spinner(title: &str, stage: &str) -> ProcessingStage {
    ProcessingStage {
        stage: stage.to_string(),
        title: title.to_string(),
        html: r#"<div class="flex items-center gap-3"><span class="loading loading-spinner loading-md"></span><span>Processing...</span></div>"#.to_string(),
        progress: 10,
    }
}

fn error_stage(stage: &str, title: &str, msg: &str) -> ProcessingStage {
    ProcessingStage {
        stage: stage.to_string(),
        title: title.to_string(),
        html: format!("<div class='alert alert-error'><span>Error: {msg}</span></div>"),
        progress: 0,
    }
}

pub async fn run(
    state: StateManager,
    request_id: String,
    client: Arc<Client>,
    s3_client: Arc<aws_sdk_s3::Client>,
    cfg: Arc<Config>,
    applicant_name: String,
    work_address: String,
    property_address: String,
    file_data: Vec<(String, Vec<u8>)>,
) {
    // Emit spinners immediately
    for (stage, title) in [
        ("consolidation_agent", "Final Analysis & Recommendation"),
        ("kyc_agent", "Customer Background Report"),
        ("doc_extraction_agent", "Document Extraction Results"),
        ("property_research_agent", "Property Report"),
    ] {
        state.push_stage(&request_id, spinner(title, stage));
    }

    // Run three agents in parallel
    let (kyc_res, doc_res, prop_res) = tokio::join!(
        agents::invoke_kyc(&client, &cfg.kyc_arn, &applicant_name, &work_address),
        async {
            tracing::info!("doc_extraction: {} files received", file_data.len());
            let mut extractions = Vec::new();
            for (filename, bytes) in &file_data {
                tracing::info!("doc_extraction: file='{}' size={}", filename, bytes.len());
                if filename.to_lowercase().ends_with(".pdf") {
                    tracing::info!("doc_extraction: invoking agent for '{}'", filename);
                    let b64 = crate::pdf::encode_pdf(bytes);
                    match agents::invoke_doc_extraction(&client, &cfg.doc_arn, &b64).await {
                        Ok(v) => {
                            tracing::info!("doc_extraction: agent response = {}", v);
                            if let Some(arr) = v.get("extractions").and_then(|e| e.as_array()) {
                                extractions.extend(arr.clone());
                            } else {
                                extractions.push(v);
                            }
                        }
                        Err(e) => {
                            tracing::error!("doc_extraction: agent error = {e:#?}");
                            extractions.push(serde_json::json!({ "error": e.to_string() }));
                        }
                    }
                } else {
                    tracing::warn!("doc_extraction: skipping '{}' (not a .pdf)", filename);
                }
            }
            Ok::<Value, Box<dyn std::error::Error + Send + Sync>>(
                serde_json::json!({ "extractions": extractions }),
            )
        },
        agents::invoke_property_research(
            &client,
            &cfg.property_arn,
            &property_address,
            &cfg.s3_bucket,
        ),
    );

    let mut progress = 20u8;

    let kyc_text = match &kyc_res {
        Ok(v) => {
            let html = format_agent_output("kyc_agent", v, &s3_client).await;
            state.push_stage(&request_id, ProcessingStage { stage: "kyc_agent".into(), title: "Customer Background Report".into(), html, progress });
            v.as_str().map(|s| s.to_string()).unwrap_or_else(|| v.to_string())
        }
        Err(e) => {
            tracing::error!("kyc_agent error = {e:#?}");
            state.push_stage(&request_id, error_stage("kyc_agent", "Customer Background Report", &e.to_string()));
            "No data available".to_string()
        }
    };
    progress += 20;

    let doc_text = match &doc_res {
        Ok(v) => {
            let html = format_agent_output("doc_extraction_agent", v, &s3_client).await;
            state.push_stage(
                &request_id,
                ProcessingStage {
                    stage: "doc_extraction_agent".into(),
                    title: "Document Extraction Results".into(),
                    html,
                    progress,
                },
            );
            v.to_string()
        }
        Err(e) => {
            state.push_stage(&request_id, error_stage("doc_extraction_agent", "Document Extraction Results", &e.to_string()));
            "No data available".to_string()
        }
    };
    progress += 20;

    let prop_text = match &prop_res {
        Ok(v) => {
            let html = format_agent_output("property_research_agent", v, &s3_client).await;
            state.push_stage(
                &request_id,
                ProcessingStage {
                    stage: "property_research_agent".into(),
                    title: "Property Report".into(),
                    html,
                    progress,
                },
            );
            v.to_string()
        }
        Err(e) => {
            state.push_stage(&request_id, error_stage("property_research_agent", "Property Report", &e.to_string()));
            "No data available".to_string()
        }
    };

    // Consolidation
    match agents::invoke_consolidation(
        &client,
        &cfg.consolidation_arn,
        &kyc_text,
        &doc_text,
        &prop_text,
    )
    .await
    {
        Ok(v) => {
            let html = format_agent_output("consolidation_agent", &v, &s3_client).await;
            state.push_stage(
                &request_id,
                ProcessingStage {
                    stage: "consolidation_agent".into(),
                    title: "Final Analysis & Recommendation".into(),
                    html,
                    progress: 100,
                },
            );
        }
        Err(e) => {
            state.push_stage(
                &request_id,
                error_stage("consolidation_agent", "Final Analysis & Recommendation", &e.to_string()),
            );
        }
    }

    state.set_complete(&request_id);
}
