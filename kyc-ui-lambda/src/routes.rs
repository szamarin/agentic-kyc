use std::sync::Arc;
use std::time::Duration;

use axum::{
    extract::{Multipart, State},
    http::StatusCode,
    response::{
        sse::{Event, KeepAlive, Sse},
        Html, IntoResponse, Response,
    },
};
use uuid::Uuid;

use crate::{models::RequestStatus, processing, state::StateManager, AppState};

pub async fn index(State(app): State<Arc<AppState>>) -> impl IntoResponse {
    let ctx = tera::Context::new();
    match app.tera.render("index.html", &ctx) {
        Ok(html) => Html(html).into_response(),
        Err(e) => (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()).into_response(),
    }
}

pub async fn submit(
    State(app): State<Arc<AppState>>,
    mut multipart: Multipart,
) -> Response {
    let mut applicant_name = String::new();
    let mut work_address = String::new();
    let mut property_address = String::new();
    let mut file_data: Vec<(String, Vec<u8>)> = Vec::new();

    tracing::info!("submit: parsing multipart");
    loop {
        match multipart.next_field().await {
            Err(e) => { tracing::error!("multipart error: {}", e); break; }
            Ok(None) => break,
            Ok(Some(field)) => {
                let name = field.name().unwrap_or("").to_string();
                let fname = field.file_name().map(|s| s.to_string());
                tracing::info!("multipart field: name='{}' file_name={:?}", name, fname);
                match name.as_str() {
                    "applicant_name" => applicant_name = field.text().await.unwrap_or_default(),
                    "work_address"   => work_address   = field.text().await.unwrap_or_default(),
                    "property_address" => property_address = field.text().await.unwrap_or_default(),
                    "supporting_docs" => {
                        let filename = fname.unwrap_or_else(|| "upload".to_string());
                        if let Ok(bytes) = field.bytes().await {
                            tracing::info!("multipart: file='{}' size={}", filename, bytes.len());
                            if !bytes.is_empty() {
                                file_data.push((filename, bytes.to_vec()));
                            }
                        }
                    }
                    other => tracing::warn!("multipart: unknown field '{}'", other),
                }
            }
        }
    }

    if applicant_name.trim().is_empty()
        || work_address.trim().is_empty()
        || property_address.trim().is_empty()
    {
        let mut ctx = tera::Context::new();
        ctx.insert("message", "Please complete all required fields before submitting.");
        return match app.tera.render("components/results/error.html", &ctx) {
            Ok(html) => (StatusCode::BAD_REQUEST, Html(html)).into_response(),
            Err(e) => (StatusCode::INTERNAL_SERVER_ERROR, e.to_string()).into_response(),
        };
    }

    let request_id = Uuid::new_v4().simple().to_string();
    let state = StateManager::default();
    state.create(&request_id);

    // Spawn processing — runs concurrently while SSE stream is open in this invocation
    let proc_state = state.clone();
    let client = app.bedrock_client.clone();
    let s3_client = app.s3_client.clone();
    let cfg = app.config.clone();
    let rid = request_id.clone();
    tokio::spawn(async move {
        processing::run(proc_state, rid, client, s3_client, cfg, applicant_name, work_address, property_address, file_data).await;
    });

    // Return SSE stream directly — keeps Lambda alive until complete
    let stream = async_stream::stream! {
        let mut last_count = 0usize;
        loop {
            let snapshot = state.get_snapshot(&request_id);
            let Some(snap) = snapshot else {
                yield Ok::<Event, std::convert::Infallible>(Event::default().event("error").data("Request expired."));
                break;
            };

            if snap.stages.len() > last_count {
                for stage in &snap.stages[last_count..] {
                    let payload = serde_json::to_string(stage).unwrap_or_default();
                    yield Ok(Event::default().event("partial").data(payload));
                }
                last_count = snap.stages.len();
            }

            match &snap.status {
                RequestStatus::Complete => {
                    yield Ok(Event::default().event("complete").data("done"));
                    break;
                }
                RequestStatus::Error(msg) => {
                    yield Ok(Event::default().event("error").data(msg.clone()));
                    break;
                }
                RequestStatus::Processing => {}
            }

            tokio::time::sleep(Duration::from_millis(500)).await;
        }
    };

    Sse::new(stream)
        .keep_alive(KeepAlive::default())
        .into_response()
}
