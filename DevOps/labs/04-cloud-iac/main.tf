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
  region = "ap-northeast-2" # 서울

  default_tags {
    tags = { Project = "notes-cloud" }
  }
}

variable "my_ip" {
  description = "접속을 허용할 내 공인 IPv4 주소"
  type        = string

  validation {
    condition     = can(cidrhost("${var.my_ip}/32", 0))
    error_message = "IPv4 주소만 적는다. 예: 203.0.113.10"
  }
}

output "url" {
  value = "http://${aws_lb.main.dns_name}"
}
