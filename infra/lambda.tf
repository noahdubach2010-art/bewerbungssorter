locals {
  lambda_zip_path = "${path.module}/../build/lambda.zip"
}

resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-processor"
  retention_in_days = 14
}

resource "aws_lambda_function" "processor" {
  function_name    = "${var.project_name}-${var.environment}-processor"
  role             = local.lambda_role_arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  filename         = local.lambda_zip_path
  source_code_hash = filebase64sha256(local.lambda_zip_path)
  timeout          = 100
  memory_size      = 512

  environment {
    variables = {
      GEMINI_API_KEY         = var.gemini_api_key
      GEMINI_MODEL           = var.gemini_model
      DYNAMODB_TABLE         = aws_dynamodb_table.candidates.name
      BUCKET_NAME            = data.aws_s3_bucket.applications.id
      SCORE_TOP_THRESHOLD    = tostring(var.score_top_threshold)
      SCORE_REVIEW_THRESHOLD = tostring(var.score_review_threshold)
    }
  }

  depends_on = [aws_cloudwatch_log_group.lambda_logs]
}

resource "aws_lambda_permission" "allow_s3" {
  statement_id  = "AllowExecutionFromS3Bucket"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.processor.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = data.aws_s3_bucket.applications.arn
}