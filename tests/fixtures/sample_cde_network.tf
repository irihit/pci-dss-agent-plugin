# Synthetic Terraform IaC fixture with intentional PCI-DSS v4.0.1 violations.

resource "aws_security_group" "cde_payment_db" {
  name        = "cde-payment-db-sg"
  description = "Payment database security group"

  # Intentional Req 1.3.1 / 1.4.1 Blocker: public ingress to CDE database
  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # Intentional Req 1.3.2 gap: unrestricted egress
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_db_instance" "payment_db" {
  identifier          = "payment-db"
  engine              = "postgres"
  instance_class      = "db.t3.medium"
  publicly_accessible = true  # Intentional Req 1.4.4 Blocker
  storage_encrypted   = false # Intentional Req 3.5.1 Blocker
}

resource "aws_lb_listener" "checkout_https" {
  load_balancer_arn = "arn:aws:elasticloadbalancing:us-east-1:000000000000:loadbalancer/app/checkout/0001"
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-2016-08" # Intentional Req 4.2.1 Blocker (allows TLS 1.0/1.1)
}

resource "aws_cloudwatch_log_group" "payment_audit" {
  name              = "/cde/payment-api/audit"
  retention_in_days = 7 # Intentional Req 10.5.1 violation (< 365 days, no archival)
}
