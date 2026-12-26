#!/usr/bin/env bash
# destroy 뒤에 요금이 나올 수 있는 자원이 남았는지 확인한다. 조회만 하고 지우지 않는다.
export AWS_DEFAULT_REGION=ap-northeast-2 AWS_PAGER=""
fail=0

check() { # 이름, aws 인자...
    local name=$1 out
    shift
    if ! out=$(aws "$@" --output text); then echo "FAIL $name: 조회 실패"; fail=1; return; fi
    if [ -z "$out" ] || [ "$out" = "None" ]; then echo "OK   $name 없음"; else echo "FAIL $name 남음: $out"; fail=1; fi
}

tag="Name=tag:Project,Values=notes-cloud"
check "EC2"     ec2 describe-instances --filters "$tag" "Name=instance-state-name,Values=pending,running,stopping,stopped" --query 'Reservations[].Instances[].InstanceId'
check "디스크"   ec2 describe-volumes --filters "$tag" --query 'Volumes[].VolumeId'
check "VPC"     ec2 describe-vpcs --filters "$tag" --query 'Vpcs[].VpcId'
check "ALB"     elbv2 describe-load-balancers --query "LoadBalancers[?LoadBalancerName=='notes-cloud'].LoadBalancerName"
check "RDS"     rds describe-db-instances --query "DBInstances[?DBInstanceIdentifier=='notes-cloud'].DBInstanceIdentifier"
check "RDS 스냅샷" rds describe-db-snapshots --query "DBSnapshots[?DBInstanceIdentifier=='notes-cloud'].DBSnapshotIdentifier"
check "비밀값"   secretsmanager list-secrets --query "SecretList[?starts_with(Name, 'rds!')].Name"
exit $fail
