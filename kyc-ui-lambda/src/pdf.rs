use base64::{engine::general_purpose::STANDARD, Engine};

/// Base64-encode raw PDF bytes to send to the doc extraction agent.
/// The agent handles PDF splitting and page rendering internally.
pub fn encode_pdf(pdf_bytes: &[u8]) -> String {
    STANDARD.encode(pdf_bytes)
}
