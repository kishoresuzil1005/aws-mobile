variable "verified_email" {
  description = "Email address to verify with SES for sending emails"
  type        = string
  default     = "admin@yourdomain.com" # Replace with real email during apply
}

resource "aws_ses_email_identity" "admin" {
  email = var.verified_email
}
