# 4단계 실습: 클라우드 + IaC

3단계의 구조를 AWS로 옮기고, 네트워크부터 DB까지 모두 Terraform 코드로 만든다. ([전체 로드맵](../../docs/infra-roadmap.md) · [3단계](../03-availability/README.md))

```text
                  ┌───────────────── VPC 10.0.0.0/16 ─────────────────┐
                  │  public subnet (AZ a, c)      private subnet (a, c) │
내 PC ──:80──▶ ALB ──:8000──▶ EC2 2대(Auto Scaling) ──:5432──▶ RDS PostgreSQL
                  └───────────────────────────────────────────────────┘
                                   │ IAM 역할
                                   └──▶ Secrets Manager (DB 비밀번호)
```

> **이 실습은 실제 요금이 나온다.** 켜 두면 시간당 약 $0.11이다. 시작한 날 **10번(정리)까지** 끝낸다. 오늘 끝까지 할 시간이 없으면 `apply`하지 않는다.

**완료 기준**

- [ ] 예산 알림을 먼저 만들었다
- [ ] `bash check.sh`가 모두 `OK`
- [ ] 서버 1대를 없애도 사람이 손대지 않고 2대로 돌아온다
- [ ] `destroy` 후 `apply`로 같은 구조를 복구
- [ ] 마지막 `destroy` 후 `bash leftovers.sh`가 모두 `OK`
- [ ] 구성도, ADR, 장애 실험 기록 작성

**3단계와 달라지는 것**

| | 3단계 | 4단계 |
|---|---|---|
| 서버 | PC 1대 | 서로 다른 AZ의 EC2 2대 |
| LB | Nginx 컨테이너(SPOF) | ALB. AWS가 여러 AZ에서 운영 |
| 죽은 앱 복구 | 컨테이너 재시작 | Auto Scaling이 새 서버로 교체 |
| DB | 컨테이너와 볼륨 | RDS. 설치와 디스크를 AWS가 관리 |
| 외부 차단 | `ports`를 적지 않기 | private subnet, 보안 그룹 |
| 비밀번호 | `.env` | Secrets Manager + IAM 역할 |
| 전체 구성 | `compose.yaml` | `*.tf`와 state |

## 1. 비용과 안전 규칙

2026-12-24 AWS 공개 단가(서울, 세금과 데이터 전송료 제외)로 계산한 값이다.

| 자원 | 시간당 |
|---|---|
| ALB 1개 (1 LCU 포함) | $0.0305 |
| EC2 t3.micro 2대 | $0.0260 |
| RDS db.t4g.micro 1대 | $0.0250 |
| 공인 IPv4 4개 (ALB 2, EC2 2) | $0.0200 |
| 디스크, 비밀값 | 약 $0.006 |
| **합계** | **약 $0.11** (4시간 약 $0.5, 하루 약 $2.6) |

- `apply`하기 전에 항상 `plan`을 읽는다. 특히 마지막 줄의 `add`, `change`, `destroy` 개수를 본다.
- **Free 플랜**은 크레딧을 다 쓰거나 가입 6개월이 지나면 계정이 닫힌다. 콘솔의 "Upgrade plan"은 누르지 않는다.
- Free 플랜은 사양을 제한한다. RDS는 micro만 되고 백업 보관 기간도 짧게 제한된다. 이 실습은 그 안에 맞췄다.
- **state 파일(`terraform.tfstate`)을 지우지 않는다.** Terraform이 만든 자원의 목록이다. 잃어버리면 `destroy`가 아무것도 지우지 못한다.

## 2. 준비

모든 명령은 Ubuntu 터미널에서 실행한다. Docker는 필요 없다.

**도구 설치**

```bash
sudo apt update && sudo apt install -y unzip gpg wget

# Terraform (HashiCorp 공식 저장소)
wget -qO- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install -y terraform

# AWS CLI v2
curl -fsSL https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o /tmp/awscli.zip
unzip -q /tmp/awscli.zip -d /tmp && sudo /tmp/aws/install

terraform version    # 1.17 이상, 2.0 미만
aws --version        # 2.32 이상 (aws login에 필요)
```

**로그인용 사용자**

루트 계정은 모든 것을 할 수 있어 평소 작업에 쓰지 않는다. 루트에 MFA(2단계 인증)를 켠 뒤, 콘솔의 **IAM → 사용자 → 사용자 생성**에서 다음과 같이 만든다.

- 이름 `lab-admin`, 콘솔 접근 허용
- 권한: 정책 직접 연결 → `AdministratorAccess`
- 만든 뒤 이 사용자에도 MFA를 켠다

액세스 키는 만들지 않는다. 파일에 남는 장기 키 대신 만료되는 임시 자격 증명을 쓴다.

```bash
aws configure set region ap-northeast-2
aws login                       # 브라우저에서 lab-admin으로 로그인
aws sts get-caller-identity     # Arn이 user/lab-admin으로 끝나야 한다
```

브라우저가 열리지 않으면 `aws login --remote`를 쓴다.

## 3. 예산 알림부터

```bash
cd /mnt/c/Creator/It-study/It-study/DevOps/labs/04-cloud-iac/budget
echo 'email = "내 이메일"' > terraform.tfvars    # 실제 주소로 바꾼다. 커밋되지 않는다
terraform init
terraform apply      # 1 to add인지 확인하고 yes
cd ..
```

한 달 사용액이 $5, $10, $20를 넘으면 메일이 온다. [budget/main.tf](budget/main.tf)에서 `include_credit = false`를 찾아본다. 이 줄이 없으면 왜 알림이 오지 않을까?

**알림은 안전장치가 아니다.** 비용 집계가 늦어 뒤늦게 올 수 있고, 자원을 끄지도 않는다. 확실한 방법은 `destroy`뿐이다.

## 4. 파일 읽기

실행 전에 답을 찾아본다.

- [network.tf](network.tf): public subnet과 private subnet을 가르는 것은 어느 줄인가? 인터넷에서 EC2의 8000번에 바로 접속할 수 있는가?
- [db.tf](db.tf): DB 비밀번호는 어디에 적혀 있는가?
- [app.tf](app.tf): EC2가 읽을 수 있는 비밀값은 몇 개인가? 헬스체크는 왜 `/health`가 아니라 `/live`인가?
- [user_data.sh.tftpl](user_data.sh.tftpl): 1단계에서 손으로 친 명령 중 무엇이 여기에 있는가?

## 5. 만들기

내 공인 IP에서만 접속되게 한다. 이 앱에는 로그인이 없기 때문이다.

```bash
echo "my_ip = \"$(curl -4s https://checkip.amazonaws.com)\"" > terraform.tfvars
cat terraform.tfvars

terraform init
terraform fmt -check && terraform validate
terraform plan -out lab.tfplan      # 아직 아무것도 만들지 않는다
```

`plan`에서 확인할 것: 모두 `add`이고 `change`와 `destroy`는 0인가? `aws_nat_gateway`처럼 예상하지 못한 자원은 없는가?

**여기부터 요금이 나온다.** 시작 시각을 적어 둔다.

```bash
terraform apply lab.tfplan          # 저장한 plan 그대로 실행한다. 다시 묻지 않는다
bash check.sh
bash load.sh 10
curl -d '{"body":"첫 메모"}' "$(terraform output -raw url)/notes"
```

`apply`는 RDS가 준비되고 서버 2대가 헬스체크를 통과할 때까지 기다린다. 출력에서 어떤 자원이 먼저 만들어지는지 본다. 순서를 적어 준 적이 없는데 왜 DB가 서버보다 먼저일까?

## 6. 경계 확인

**DB는 밖에서 닿지 않는다**

```bash
db=$(aws rds describe-db-instances --db-instance-identifier notes-cloud --query 'DBInstances[0].Endpoint.Address' --output text)
getent hosts "$db"                                   # 10.0.10.x 또는 10.0.11.x
timeout 5 bash -c "</dev/tcp/$db/5432"; echo $?      # 124: 응답이 없어 시간 초과
```

**EC2는 ALB를 거쳐야만 닿는다**

```bash
ip=$(aws ec2 describe-instances --filters Name=tag:Name,Values=notes-cloud-app Name=instance-state-name,Values=running --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
curl -m 5 "http://$ip:8000/live"                     # 시간 초과
```

공인 IP가 있어도 보안 그룹이 막는다. 2단계의 "연결 거부"와 달리 시간 초과가 나는 이유는, 보안 그룹이 거절 응답 없이 패킷을 버리기 때문이다.

**SSH 없이 서버에 들어가기**

콘솔의 **EC2 → 인스턴스 → `notes-cloud-app` 선택 → 연결 → Session Manager**로 들어간다. 22번 포트도, 키 파일도 없다.

```bash
systemctl status notes-api
sudo tail -n 20 /var/log/cloud-init-output.log
```

## 7. 장애 실험

실행 전에 "예상" 칸을 먼저 채운다.

| 실험 | 방법 | 예상 | 실제 |
|---|---|---|---|
| A. 서버 1대 삭제 | 아래 명령 | | |
| B. 몰래 바꾼 설정 | 아래 명령 | | |
| C. 새 버전 배포 | `app.py` 수정 후 `apply` | | |
| D. DB 중지 | 아래 명령 | | |

터미널 두 개를 쓴다. 첫 터미널에서 `bash load.sh 600`으로 요청을 보내고, 둘째 터미널에서 실험한다. `Ctrl+C`를 누르면 집계가 나오지 않으니 필요한 만큼의 초를 적는다.

**A. 서버 1대 삭제**

```bash
id=$(aws ec2 describe-instances --filters Name=tag:Name,Values=notes-cloud-app Name=instance-state-name,Values=running --query 'Reservations[0].Instances[0].InstanceId' --output text)
aws ec2 terminate-instances --instance-ids "$id"

# 1분마다 확인한다
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names notes-cloud --query 'AutoScalingGroups[0].Instances[].[InstanceId,LifecycleState,HealthStatus]' --output table
```

2대로 돌아온 뒤 `terraform plan`을 실행한다. 서버가 바뀌었는데 Terraform은 왜 변경이 없다고 할까?

**B. 몰래 바꾼 설정**

누군가 콘솔에서 서버를 1대로 줄였다고 하자. 코드와 실제가 어긋난 상태를 **drift**라고 한다.

```bash
aws autoscaling update-auto-scaling-group --auto-scaling-group-name notes-cloud --min-size 1 --desired-capacity 1
terraform plan      # 무엇이 달라졌다고 나오는가?
terraform apply     # 코드에 적힌 상태로 되돌린다
```

Terraform은 **state에 있는 자원**만 비교한다. 콘솔에서 새로 만든 자원은 `plan`에 나오지 않고 `destroy`로 지워지지도 않는다.

**C. 새 버전 배포**

`app.py`의 `{"status": "ok"}`를 `{"status": "ok", "version": 2}`로 바꾼다.

```bash
terraform plan      # 어떤 자원이 바뀌는가?
terraform apply
aws autoscaling describe-instance-refreshes --auto-scaling-group-name notes-cloud --query 'InstanceRefreshes[0].[Status,PercentageComplete]' --output text
curl "$(terraform output -raw url)/health"
```

`apply`는 교체를 **시작만** 하고 끝난다. 상태가 `Successful`이 될 때까지 기다린다. 3단계 `deploy.sh`와 순서가 어떻게 다른가? 끝나면 `app.py`를 되돌린다. 되돌린 내용은 8번에서 함께 반영된다.

**D. DB 중지**

```bash
aws rds stop-db-instance --db-instance-identifier notes-cloud > /dev/null

# 중지에는 시간이 걸린다. stopped가 나올 때까지 30초마다 확인한다
until s=$(aws rds describe-db-instances --db-instance-identifier notes-cloud --query 'DBInstances[0].DBInstanceStatus' --output text); echo "$s"; [ "$s" = stopped ]; do sleep 30; done

url=$(terraform output -raw url)
curl -i "$url/live"
curl -i "$url/health"

aws rds start-db-instance --db-instance-identifier notes-cloud > /dev/null
aws rds wait db-instance-available --db-instance-identifier notes-cloud
curl -i "$url/health"
```

<details>
<summary>예상 결과 (실험 후에 펼치기)</summary>

> 이 결과는 설정에서 추론한 것이고 실제 AWS에서 아직 확인하지 않았다. 다르게 나오면 관찰한 값을 믿고 `notes.md`에 적는다.

- **A:** 남은 1대가 계속 응답한다. 삭제되는 순간의 요청은 일부 실패할 수 있다. Auto Scaling이 새 서버를 만들고, 패키지 설치와 헬스체크가 끝나면 2대가 된다. Terraform은 서버 하나하나가 아니라 "2대를 유지하는 그룹"을 관리하므로 변경이 없다.
- **B:** `min_size`와 `desired_capacity`가 `1 -> 2`로 나온다. `apply`하면 서버가 다시 늘어난다.
- **C:** 시작 템플릿의 `user_data`가 바뀌고 그룹이 새 버전을 가리킨다. 서버를 1대씩 없애고 새로 만든다. 3단계와 달리 옛 서버를 먼저 빼므로 교체 중에는 1대로 버틴다.
- **D:** `/live`는 200, `/health`는 503이다. ALB가 `/live`를 보므로 서버는 교체되지 않는다. DB를 켜면 앱을 다시 시작하지 않아도 회복된다. DB는 3단계와 마찬가지로 SPOF다.

</details>

## 8. 부수고 똑같이 다시 만들기

`destroy`는 서버와 **DB의 메모를 모두 지운다.** 백업도 남기지 않도록 설정했다.

```bash
terraform plan -destroy     # 지울 목록을 먼저 읽는다
terraform destroy
bash leftovers.sh           # 모두 OK

terraform apply
bash check.sh
curl "$(terraform output -raw url)/notes"
```

콘솔을 한 번도 누르지 않고 네트워크, 권한, 서버, DB가 돌아왔다. 돌아오지 않은 것은 무엇인가? **코드는 구조를 복구하고, 데이터는 백업이 복구한다.**

## 9. 기록

이 폴더에 `notes.md`를 만들어 남긴다. 계정 번호와 공인 IP는 적지 않는다.

```markdown
## 구성도
(VPC, subnet 4개, 보안 그룹 3개, SPOF에 표시)

## ADR: NAT Gateway 없이 EC2를 public subnet에 둔다
- 상황:
- 결정:
- 포기한 것:

## 장애 실험
(7번 표)

## 비용
(시작·종료 시각, 예상 금액, 며칠 뒤 Billing에서 확인한 금액)

## 3단계보다 나아진 것 / 그대로인 것
```

마지막 항목의 힌트: 새 버전을 낼 때마다 내 PC에서 `apply`했다. 테스트가 깨진 코드를 배포하면 누가 막는가? 배포가 실패하면 어떻게 되돌리는가? 내 PC가 없으면 누가 배포하는가? 이 질문이 5단계(배포 자동화)의 출발점이다.

## 10. 정리 (반드시 오늘)

**DB의 메모까지 모두 사라진다.**

```bash
terraform destroy
bash leftovers.sh           # 모두 OK일 때까지 끝난 것이 아니다
```

- `leftovers.sh`는 이 실습이 만든 이름과 태그로만 찾는다. 콘솔에서 따로 만든 것은 직접 확인한다.
- 다음 날과 며칠 뒤 콘솔의 **Billing → Bills**에서 금액이 더 늘지 않는지 본다.
- 예산 알림은 남겨 둔다. 지우려면 `budget` 폴더에서 `terraform destroy`를 실행한다.
- `aws logout`으로 로그인 정보를 지운다.

## 막힐 때

| 증상 | 확인 |
|---|---|
| `No valid credential sources found`, `ExpiredToken` | `aws login`을 다시 하고 `aws sts get-caller-identity` |
| `FreeTierRestrictionError`, `not eligible for Free Tier` | 플랜이 허용하지 않는 사양이다. 업그레이드하지 말고 오류에 나온 항목을 확인한다 |
| `apply`가 서버를 기다리다 시간 초과 | Session Manager로 들어가 `/var/log/cloud-init-output.log`, `journalctl -u notes-api`. **그동안에도 요금은 나온다** |
| `apply`가 중간에 실패 | 만들어진 자원은 남아 있다. 고쳐서 다시 `apply`하거나 `destroy`한다 |
| 브라우저와 `curl`이 모두 시간 초과 | 내 IP가 바뀌었을 수 있다. `terraform.tfvars`를 다시 만들고 `apply` |
| 502 | 정상 서버가 응답하지 못했다. 서버의 `systemctl status notes-api` |
| 503 | 본문이 JSON이면 DB 문제, HTML이면 ALB 뒤에 정상 서버가 없다 |
| 바꾼 것이 없는데 `plan`에 `image_id` 변경 | Ubuntu 이미지가 새로 나왔다. 적용하면 서버가 교체된다 |
| `destroy`가 실패 | 오류의 자원을 확인하고 다시 실행한다. 남긴 채 끝내지 않는다 |

## 이번에 뺀 것

- **NAT Gateway:** 서버를 private subnet에 두면서 패키지를 받으려면 필요하지만, 시간당 요금이 이 구성의 다른 자원보다 비싸다. 대신 보안 그룹으로 막았다. 운영 환경이라면 서버도 private subnet에 둔다.
- **HTTPS와 도메인:** 인증서를 발급하려면 도메인이 필요하다. 그래서 내 IP에서만 접속되게 했다. 오가는 내용은 암호화되지 않으니 개인정보를 메모로 쓰지 않는다.
- **RDS 이중화와 백업:** `multi_az`를 켜면 DB 요금이 약 두 배가 된다. 운영 DB라면 이중화, 백업, 삭제 방지가 모두 필요하다.
- **Redis:** 방문 수 실험은 3단계에서 끝났다. 이번 앱에는 공유할 상태가 DB뿐이다.
- **원격 state:** 혼자 한 PC에서 쓰므로 로컬 파일로 충분하다. 여럿이 쓰거나 자동 배포를 하려면 S3 같은 공용 저장소와 잠금이 필요하다.
