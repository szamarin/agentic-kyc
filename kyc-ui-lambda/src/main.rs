mod agents;
mod formatter;
mod models;
mod pdf;
mod processing;
mod routes;
mod state;

use std::sync::Arc;

use aws_sdk_bedrockagentcore::Client;
use axum::{routing::get, routing::post, Router};
use lambda_http::{run_with_streaming_response, Error};
use tera::Tera;

use processing::Config;
use state::StateManager;

pub struct AppState {
    pub tera: Tera,
    pub state: StateManager,
    pub bedrock_client: Arc<Client>,
    pub s3_client: Arc<aws_sdk_s3::Client>,
    pub config: Arc<Config>,
}

fn build_tera() -> Tera {
    let mut tera = Tera::default();
    tera.add_raw_templates(vec![
        ("base.html", include_str!("../templates/base.html")),
        ("index.html", include_str!("../templates/index.html")),
        ("components/header.html", include_str!("../templates/components/header.html")),
        ("components/form.html", include_str!("../templates/components/form.html")),
        ("components/results/loading.html", include_str!("../templates/components/results/loading.html")),
        ("components/results/error.html", include_str!("../templates/components/results/error.html")),
        ("components/results/empty.html", include_str!("../templates/components/results/empty.html")),
        ("components/results/partial.html", include_str!("../templates/components/results/partial.html")),
        ("components/results/report.html", include_str!("../templates/components/results/report.html")),
    ])
    .expect("failed to load templates");
    tera
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    if std::env::var("AWS_LAMBDA_RUNTIME_API").is_ok() {
        tracing_subscriber::fmt()
            .with_env_filter(tracing_subscriber::EnvFilter::from_default_env())
            .json()
            .init();
    } else {
        tracing_subscriber::fmt()
            .with_env_filter(tracing_subscriber::EnvFilter::from_default_env())
            .init();
    }

    // Load .env when running locally (not in Lambda)
    if std::env::var("AWS_LAMBDA_RUNTIME_API").is_err() {
        dotenvy::from_path("../.env").ok();
    }

    let aws_cfg = aws_config::load_from_env().await;
    let bedrock_client = Arc::new(Client::new(&aws_cfg));
    let s3_client = Arc::new(aws_sdk_s3::Client::new(&aws_cfg));

    let config = Arc::new(Config {
        kyc_arn: std::env::var("KYC_AGENT_ARN").unwrap_or_default(),
        doc_arn: std::env::var("DOC_EXTRACTION_AGENT_ARN").unwrap_or_default(),
        property_arn: std::env::var("PROPERTY_RESEARCH_AGENT_ARN").unwrap_or_default(),
        consolidation_arn: std::env::var("CONSOLIDATION_AGENT_ARN").unwrap_or_default(),
        s3_bucket: std::env::var("S3_BUCKET_NAME").unwrap_or_default(),
    });

    let app_state = Arc::new(AppState {
        tera: build_tera(),
        state: StateManager::default(),
        bedrock_client,
        s3_client,
        config,
    });

    let app = Router::new()
        .route("/", get(routes::index))
        .route(
            "/submit",
            post(routes::submit).layer(axum::extract::DefaultBodyLimit::max(50 * 1024 * 1024)),
        )
        .with_state(app_state);

    if std::env::var("AWS_LAMBDA_RUNTIME_API").is_ok() {
        run_with_streaming_response(app).await
    } else {
        let addr = std::net::SocketAddr::from(([127, 0, 0, 1], 9000));
        tracing::info!("Listening on http://{addr}");
        let listener = tokio::net::TcpListener::bind(addr).await?;
        axum::serve(listener, app).await.map_err(Into::into)
    }
}
