resource "random_id" "bucket_suffix" {
  byte_length = 4
}

locals {
  bucket_name = "${var.project_name}-${var.environment}-${random_id.bucket_suffix.hex}"
}

# Workaround fuer AWS Academy Learner Lab SCP (s3:GetBucketObjectLockConfiguration denied):
# Bucket per AWS CLI anlegen/loeschen und ueber data.aws_s3_bucket referenzieren.
resource "terraform_data" "applications_bucket" {
  input = {
    bucket = local.bucket_name
    region = var.aws_region
  }

  provisioner "local-exec" {
    command = "aws s3api head-bucket --bucket ${self.input.bucket} --region ${self.input.region} || aws s3 mb s3://${self.input.bucket} --region ${self.input.region}"
  }

  provisioner "local-exec" {
    when    = destroy
    command = "aws s3 rb s3://${self.input.bucket} --force --region ${self.input.region}"
  }
}

data "aws_s3_bucket" "applications" {
  bucket     = local.bucket_name
  depends_on = [terraform_data.applications_bucket]
}

resource "aws_s3_bucket_public_access_block" "applications" {
  bucket = data.aws_s3_bucket.applications.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "applications" {
  bucket = data.aws_s3_bucket.applications.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "terraform_data" "folders" {
  for_each = toset([
    "eingang/",
    "top-kandidaten/",
    "nachpruefung/",
    "absage/",
    "fehler/"
  ])

  input = {
    bucket = data.aws_s3_bucket.applications.id
    key    = each.value
    region = var.aws_region
  }

  provisioner "local-exec" {
    command = "aws s3api put-object --bucket ${self.input.bucket} --key ${self.input.key} --region ${self.input.region}"
  }
}

data "archive_file" "webapp_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../webapp"
  output_path = "${path.module}/../build/webapp.zip"
  excludes    = ["tests", "tests/**", "__pycache__", "**/__pycache__", "*.pyc"]
}

resource "aws_s3_object" "webapp_bundle" {
  bucket      = data.aws_s3_bucket.applications.id
  key         = "_deploy/webapp.zip"
  source      = data.archive_file.webapp_zip.output_path
  source_hash = data.archive_file.webapp_zip.output_md5
}

resource "aws_s3_bucket_notification" "eingang_trigger" {
  bucket = data.aws_s3_bucket.applications.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.processor.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "eingang/"
  }

  depends_on = [aws_lambda_permission.allow_s3]
}
