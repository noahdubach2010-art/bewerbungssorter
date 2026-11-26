locals {
  lambda_role_arn  = var.create_iam_roles ? aws_iam_role.lambda[0].arn : var.existing_lambda_role_arn
  ec2_profile_name = var.create_iam_roles ? aws_iam_instance_profile.webapp[0].name : var.existing_ec2_instance_profile_name
}

# --- Lambda Execution Role (Least Privilege) ---

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda" {
  count              = var.create_iam_roles ? 1 : 0
  name               = "${var.project_name}-${var.environment}-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

data "aws_iam_policy_document" "lambda_policy" {
  statement {
    sid     = "ReadDeleteEingangAndBundleDocs"
    effect  = "Allow"
    actions = ["s3:GetObject", "s3:DeleteObject"]
    resources = [
      "${data.aws_s3_bucket.applications.arn}/eingang/*",
      "${data.aws_s3_bucket.applications.arn}/documents/*"
    ]
  }

  statement {
    sid       = "ReadJobProfileConfig"
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${data.aws_s3_bucket.applications.arn}/_config/*"]
  }

  statement {
    sid     = "WriteSortedPDFs"
    effect  = "Allow"
    actions = ["s3:PutObject", "s3:PutObjectTagging", "s3:DeleteObject"]
    resources = [
      "${data.aws_s3_bucket.applications.arn}/top-kandidaten/*",
      "${data.aws_s3_bucket.applications.arn}/nachpruefung/*",
      "${data.aws_s3_bucket.applications.arn}/absage/*",
      "${data.aws_s3_bucket.applications.arn}/fehler/*"
    ]
  }

  statement {
    sid       = "WriteCandidateRecords"
    effect    = "Allow"
    actions   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"]
    resources = [aws_dynamodb_table.candidates.arn]
  }

  statement {
    sid       = "WriteLambdaLogs"
    effect    = "Allow"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.lambda_logs.arn}:*"]
  }
}

resource "aws_iam_role_policy" "lambda_inline" {
  count  = var.create_iam_roles ? 1 : 0
  name   = "${var.project_name}-${var.environment}-lambda-least-privilege"
  role   = aws_iam_role.lambda[0].id
  policy = data.aws_iam_policy_document.lambda_policy.json
}

# --- EC2 Web-App Instance Role (Least Privilege) ---

data "aws_iam_policy_document" "ec2_assume" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "webapp" {
  count              = var.create_iam_roles ? 1 : 0
  name               = "${var.project_name}-${var.environment}-ec2-role"
  assume_role_policy = data.aws_iam_policy_document.ec2_assume.json
}

data "aws_iam_policy_document" "webapp_policy" {
  statement {
    sid     = "UploadToEingangDocsAndSaveConfig"
    effect  = "Allow"
    actions = ["s3:PutObject"]
    resources = [
      "${data.aws_s3_bucket.applications.arn}/eingang/*",
      "${data.aws_s3_bucket.applications.arn}/documents/*",
      "${data.aws_s3_bucket.applications.arn}/_config/*"
    ]
  }

  statement {
    sid       = "ReadAndListBucketForExplorerAndDeploy"
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${data.aws_s3_bucket.applications.arn}/*"]
  }

  statement {
    sid       = "ListEingangObjects"
    effect    = "Allow"
    actions   = ["s3:ListBucket"]
    resources = [data.aws_s3_bucket.applications.arn]
  }

  statement {
    sid     = "ManageSortedPDFs"
    effect  = "Allow"
    actions = ["s3:PutObject", "s3:DeleteObject"]
    resources = [
      "${data.aws_s3_bucket.applications.arn}/top-kandidaten/*",
      "${data.aws_s3_bucket.applications.arn}/nachpruefung/*",
      "${data.aws_s3_bucket.applications.arn}/absage/*",
      "${data.aws_s3_bucket.applications.arn}/fehler/*"
    ]
  }

  statement {
    sid     = "ReadAndUpdateCandidateRecords"
    effect  = "Allow"
    actions = ["dynamodb:GetItem", "dynamodb:Query", "dynamodb:Scan", "dynamodb:UpdateItem", "dynamodb:DeleteItem"]
    resources = [
      aws_dynamodb_table.candidates.arn,
      "${aws_dynamodb_table.candidates.arn}/index/*"
    ]
  }
}

resource "aws_iam_role_policy" "webapp_inline" {
  count  = var.create_iam_roles ? 1 : 0
  name   = "${var.project_name}-${var.environment}-ec2-least-privilege"
  role   = aws_iam_role.webapp[0].id
  policy = data.aws_iam_policy_document.webapp_policy.json
}

resource "aws_iam_role_policy_attachment" "webapp_ssm" {
  count      = var.create_iam_roles ? 1 : 0
  role       = aws_iam_role.webapp[0].name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "webapp" {
  count = var.create_iam_roles ? 1 : 0
  name  = "${var.project_name}-${var.environment}-ec2-profile"
  role  = aws_iam_role.webapp[0].name
}