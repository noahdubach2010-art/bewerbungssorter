variable "aws_region" {
  description = "AWS-Region fuer alle Ressourcen"
  type        = string
  default     = "eu-central-1"
}

variable "project_name" {
  description = "Projektname fuer Ressourcen-Benennung und Tags"
  type        = string
  default     = "bewerbungs-sorter"
}

variable "environment" {
  description = "Umgebungsname (z. B. dev, prod)"
  type        = string
  default     = "dev"
}

variable "ec2_instance_type" {
  description = "EC2-Instanztyp fuer die Web-Applikation"
  type        = string
  default     = "t3.micro"
}

variable "allowed_web_cidr" {
  description = "CIDR-Bereich fuer HTTP-Zugriff (Port 80) auf die Web-App"
  type        = string
  default     = "0.0.0.0/0"
}

variable "allowed_ssh_cidr" {
  description = "Optionaler CIDR-Bereich fuer SSH (Port 22); leer lassen fuer SSM-only"
  type        = string
  default     = ""
}

variable "gemini_api_key" {
  description = "Google Gemini API Key fuer die Lambda-Funktion"
  type        = string
  sensitive   = true
}

variable "gemini_model" {
  description = "Gemini-Modell-ID fuer die PDF-Auswertung"
  type        = string
  default     = "gemini-4-hydrogen"
}

variable "score_top_threshold" {
  description = "Mindestscore fuer Kategorie top-kandidaten"
  type        = number
  default     = 80
}

variable "score_review_threshold" {
  description = "Mindestscore fuer Kategorie nachpruefung"
  type        = number
  default     = 50
}

variable "create_iam_roles" {
  description = "Eigene Least-Privilege-IAM-Rollen durch Terraform anlegen"
  type        = bool
  default     = true
}

variable "existing_lambda_role_arn" {
  description = "Fallback Role-ARN (nur falls create_iam_roles = false)"
  type        = string
  default     = ""
}

variable "existing_ec2_instance_profile_name" {
  description = "Fallback Instance-Profile-Name (nur falls create_iam_roles = false)"
  type        = string
  default     = ""
}