output "memory_id" {
  value = aws_bedrockagentcore_memory.this.id
}

output "role_arn" {
  value = aws_iam_role.this.arn
}

output "memory_strategy_id" {
  value = try(aws_bedrockagentcore_memory_strategy.user_pref[0].memory_strategy_id, null)
}
