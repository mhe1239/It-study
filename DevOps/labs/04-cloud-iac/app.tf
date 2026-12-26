# --- 앱이 가질 권한 ---
resource "aws_iam_role" "app" {
  name = "notes-cloud-app"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

# DB 비밀번호 하나만 읽을 수 있다
resource "aws_iam_role_policy" "read_db_secret" {
  name = "read-db-secret"
  role = aws_iam_role.app.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "secretsmanager:GetSecretValue"
      Resource = aws_db_instance.main.master_user_secret[0].secret_arn
    }]
  })
}

# SSH 포트를 열지 않고 SSM으로 접속한다
resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.app.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "app" {
  name = "notes-cloud-app"
  role = aws_iam_role.app.name
}

# --- 앱 서버 ---
# Canonical이 새 이미지를 내면 값이 바뀌어 plan에 서버 교체가 나올 수 있다
data "aws_ssm_parameter" "ubuntu" {
  name = "/aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id"
}

resource "aws_launch_template" "app" {
  name                   = "notes-cloud"
  image_id               = data.aws_ssm_parameter.ubuntu.insecure_value
  instance_type          = "t3.micro"
  vpc_security_group_ids = [aws_security_group.app.id]

  user_data = base64encode(templatefile("${path.module}/user_data.sh.tftpl", {
    app        = file("${path.module}/app.py")
    db_host    = aws_db_instance.main.address
    secret_arn = aws_db_instance.main.master_user_secret[0].secret_arn
  }))

  iam_instance_profile {
    arn = aws_iam_instance_profile.app.arn
  }

  credit_specification {
    cpu_credits = "standard" # 기본값 unlimited는 CPU를 오래 쓰면 추가 요금이 나온다
  }

  metadata_options {
    http_tokens = "required" # IMDSv2만 허용한다
  }

  tag_specifications {
    resource_type = "instance"
    tags          = { Name = "notes-cloud-app", Project = "notes-cloud" }
  }

  tag_specifications {
    resource_type = "volume"
    tags          = { Project = "notes-cloud" }
  }
}

resource "aws_autoscaling_group" "app" {
  name                = "notes-cloud"
  min_size            = 2
  desired_capacity    = 2
  max_size            = 3
  vpc_zone_identifier = [for s in aws_subnet.public : s.id]
  target_group_arns   = [aws_lb_target_group.app.arn]

  # ALB 헬스체크에 실패한 서버를 새 서버로 바꾼다. 설치가 끝날 때까지 5분은 기다린다
  health_check_type         = "ELB"
  health_check_grace_period = 300

  # 2대가 모두 정상이 될 때까지 apply가 기다린다
  min_elb_capacity          = 2
  wait_for_capacity_timeout = "15m"

  launch_template {
    id      = aws_launch_template.app.id
    version = aws_launch_template.app.latest_version
  }

  # 앱이나 설정이 바뀌면 1대씩 교체한다
  instance_refresh {
    strategy = "Rolling"
    preferences {
      min_healthy_percentage = 50
    }
  }

  # 권한과 경로가 준비된 뒤에 서버를 켠다. destroy는 반대 순서로 진행된다
  depends_on = [
    aws_iam_role_policy.read_db_secret,
    aws_iam_role_policy_attachment.ssm,
    aws_lb_listener.http,
    aws_route_table_association.public,
    aws_vpc_security_group_egress_rule.app_to_internet,
    aws_vpc_security_group_ingress_rule.app_from_lb,
    aws_vpc_security_group_ingress_rule.db_from_app,
    aws_vpc_security_group_egress_rule.lb_to_app,
  ]
}

# --- 로드 밸런서 ---
resource "aws_lb" "main" {
  name               = "notes-cloud"
  load_balancer_type = "application"
  security_groups    = [aws_security_group.lb.id]
  subnets            = [for s in aws_subnet.public : s.id]
  depends_on         = [aws_internet_gateway.main]
}

resource "aws_lb_target_group" "app" {
  name                 = "notes-cloud"
  port                 = 8000
  protocol             = "HTTP"
  vpc_id               = aws_vpc.main.id
  deregistration_delay = 30 # 뺄 서버가 처리 중인 요청을 끝낼 시간

  health_check {
    path                = "/live" # DB가 끊겼다고 멀쩡한 앱 서버를 교체하지 않게 한다
    interval            = 10
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app.arn
  }
}
