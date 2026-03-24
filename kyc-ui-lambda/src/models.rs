use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProcessingStage {
    pub stage: String,
    pub title: String,
    pub html: String,
    pub progress: u8,
}

#[derive(Debug, Clone, PartialEq)]
pub enum RequestStatus {
    Processing,
    Complete,
    Error(String),
}

#[derive(Debug, Clone)]
pub struct RequestState {
    pub status: RequestStatus,
    pub stages: Vec<ProcessingStage>,
}

impl RequestState {
    pub fn new() -> Self {
        Self {
            status: RequestStatus::Processing,
            stages: Vec::new(),
        }
    }
}
