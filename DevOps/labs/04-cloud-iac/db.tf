resource "aws_db_subnet_group" "main" {
  name       = "notes-cloud"
  subnet_ids = [for s in aws_subnet.private : s.id]
}

resource "aws_db_instance" "main" {
  identifier        = "notes-cloud"
  engine            = "postgres"
  engine_version    = "16"
  instance_class    = "db.t4g.micro"
  allocated_storage = 20
  storage_type      = "gp3"
  storage_encrypted = true

  db_name                     = "notes"
  username                    = "notes"
  manage_master_user_password = true # 비밀번호를 AWS가 만들어 Secrets Manager에 둔다. state에는 남지 않는다

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.db.id]
  publicly_accessible    = false
  multi_az               = false # 비용 때문에 1대. DB는 여전히 SPOF다

  # 실습용 설정: destroy하면 데이터가 백업 없이 사라진다. 운영 DB에는 쓰지 않는다
  backup_retention_period = 0
  skip_final_snapshot     = true
}
