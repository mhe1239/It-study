# 예산 알림. 실습 자원과 state를 나눠, 실습을 destroy해도 알림은 남는다
terraform {
  required_version = "~> 1.17"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
  }
}

provider "aws" {
  region = "ap-northeast-2"
}

variable "email" {
  description = "알림을 받을 이메일"
  type        = string
}

resource "aws_budgets_budget" "lab" {
  name         = "notes-cloud-lab"
  budget_type  = "COST"
  limit_amount = "20"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  # 크레딧으로 낸 금액도 쓴 돈으로 센다. 빼지 않으면 크레딧이 남아 있는 동안 계속 0달러로 보인다
  cost_types {
    include_credit = false
    include_refund = false
  }

  dynamic "notification" {
    for_each = [5, 10, 20]
    content {
      notification_type          = "ACTUAL"
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value
      threshold_type             = "ABSOLUTE_VALUE"
      subscriber_email_addresses = [var.email]
    }
  }
}
