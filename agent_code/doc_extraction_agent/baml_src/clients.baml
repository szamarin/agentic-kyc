client<llm> BedrockNova2Lite {
  provider aws-bedrock
  options {
    model "us.amazon.nova-2-lite-v1:0"
    region "us-east-1"
    // AWS credentials are auto-detected from env vars
  }
}



// https://docs.boundaryml.com/docs/snippets/clients/retry
retry_policy Constant {
  max_retries 3
  strategy {
    type constant_delay
    delay_ms 200
  }
}

retry_policy Exponential {
  max_retries 2
  strategy {
    type exponential_backoff
    delay_ms 300
    multiplier 1.5
    max_delay_ms 10000
  }
}