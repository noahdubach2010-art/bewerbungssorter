data "aws_ami" "al2023" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023*-x86_64"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_instance" "webapp" {
  ami                         = data.aws_ami.al2023.id
  instance_type               = var.ec2_instance_type
  subnet_id                   = aws_subnet.public.id
  vpc_security_group_ids      = [aws_security_group.webapp.id]
  iam_instance_profile        = local.ec2_profile_name
  associate_public_ip_address = true
  user_data_replace_on_change = true

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  user_data = templatefile("${path.module}/templates/user_data.sh.tftpl", {
    aws_region             = var.aws_region
    bucket_name            = data.aws_s3_bucket.applications.id
    dynamodb_table_name    = aws_dynamodb_table.candidates.name
    gemini_api_key         = var.gemini_api_key
    gemini_model           = var.gemini_model
    score_top_threshold    = var.score_top_threshold
    score_review_threshold = var.score_review_threshold
    webapp_bundle_hash     = data.archive_file.webapp_zip.output_md5
  })

  depends_on = [aws_s3_object.webapp_bundle]

  tags = {
    Name = "${var.project_name}-${var.environment}-webapp"
  }
}