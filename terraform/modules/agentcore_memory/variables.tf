variable "name" {
  description = "Name of the Bedrock AgentCore Memory"
  type        = string
}

variable "event_expiry_duration" {
  description = "Duration in days for event expiry"
  type        = number
  default     = 30
}

variable "enable_user_preference_strategy" {
  description = "Whether to enable the USER_PREFERENCE memory strategy"
  type        = bool
  default     = false
}

variable "user_preference_namespaces" {
  description = "List of namespaces for the USER_PREFERENCE strategy"
  type        = list(string)
  default     = ["/users/{actorId}/preferences"]
}
