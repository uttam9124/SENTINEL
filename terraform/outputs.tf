output "instance_id" {
  description = "SENTINEL EC2 instance ID"
  value       = aws_instance.sentinel.id
}

output "public_ip" {
  description = "SENTINEL EC2 public IP"
  value       = aws_instance.sentinel.public_ip
}

output "private_ip" {
  description = "SENTINEL EC2 private IP"
  value       = aws_instance.sentinel.private_ip
}

output "instance_type" {
  description = "EC2 instance type"
  value       = aws_instance.sentinel.instance_type
}

output "security_group_id" {
  description = "SENTINEL security group ID"
  value       = aws_security_group.sentinel.id
}

output "vpc_id" {
  description = "AWS VPC ID"
  value       = data.aws_vpc.default.id
}

output "ssh_command" {
  description = "SSH connection command"
  value       = "ssh -i ~/.ssh/sentinel_ed25519 ubuntu@${aws_instance.sentinel.public_ip}"
}
