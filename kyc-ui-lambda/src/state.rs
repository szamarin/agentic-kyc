use std::collections::HashMap;
use std::sync::{Arc, Mutex};

use crate::models::{ProcessingStage, RequestState, RequestStatus};

#[derive(Clone, Default)]
pub struct StateManager(Arc<Mutex<HashMap<String, RequestState>>>);

impl StateManager {
    pub fn create(&self, id: &str) {
        self.0.lock().unwrap().insert(id.to_string(), RequestState::new());
    }

    pub fn push_stage(&self, id: &str, stage: ProcessingStage) {
        if let Some(s) = self.0.lock().unwrap().get_mut(id) {
            s.stages.push(stage);
        }
    }

    pub fn set_complete(&self, id: &str) {
        if let Some(s) = self.0.lock().unwrap().get_mut(id) {
            s.status = RequestStatus::Complete;
        }
    }

    pub fn set_error(&self, id: &str, msg: String) {
        if let Some(s) = self.0.lock().unwrap().get_mut(id) {
            s.status = RequestStatus::Error(msg);
        }
    }

    pub fn get_snapshot(&self, id: &str) -> Option<RequestState> {
        self.0.lock().unwrap().get(id).cloned()
    }
}
