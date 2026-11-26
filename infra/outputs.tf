output "webapp_url" {
  description = "Oeffentliche HTTP-URL der Web-Applikation"
  value       = "http://${aws_instance.webapp.public_ip}"
}

output "ec2_public_ip" {
  description = "Oeffentliche IP-Adresse der EC2-Instanz"
  value       = aws_instance.webapp.public_ip
}

output "ec2_instance_id" {
  description = "EC2 Instance ID (z. B. fuer AWS SSM Session Manager)"
  value       = aws_instance.webapp.id
}

output "s3_bucket_name" {
  description = "Name des privaten S3-Bewerbungs-Buckets"
  value       = data.aws_s3_bucket.applications.id
}

output "dynamodb_table_name" {
  description = "Name der DynamoDB-Kandidaten-Tabelle"
  value       = aws_dynamodb_table.candidates.name
}

output "lambda_function_name" {
  description = "Name der AWS-Lambda-Sortierfunktion"
  value       = aws_lambda_function.processor.function_name
}

output "lambda_log_group" {
  description = "CloudWatch Log Group fuer Lambda-Logs"
  value       = aws_cloudwatch_log_group.lambda_logs.name
}