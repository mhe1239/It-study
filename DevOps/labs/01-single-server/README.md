# 1단계 실습: 단일 서버

서버 한 대에 Nginx, 앱, DB를 Docker 없이 직접 올린다. ([전체 로드맵](../../docs/infra-roadmap.md))

```text
클라이언트 ──:80──▶ Nginx ──127.0.0.1:8000──▶ 메모 API ──Unix socket──▶ PostgreSQL
             외부 공개        서버 내부 전용                 서버 내부 전용
```

**완료 기준**

- [ ] `bash check.sh`가 모두 `OK`
- [ ] 앱을 강제 종료해도 스스로 복구
- [ ] 테이블을 지운 뒤 백업으로 복원
- [ ] 재부팅해도 서비스가 자동으로 시작
- [ ] 구성도, ADR, 장애 실험 기록 작성

**환경:** WSL의 Ubuntu 24.04. 모든 명령은 Ubuntu 터미널에서 실행한다. 80번과 8000번 포트가 비어 있어야 한다.

앱 코드는 주어진다. 이번 단계의 목표는 코드 작성이 아니라 연결이다. 각 절에서 **명령을 실행하기 전에 결과를 먼저 예상**해 본다.

## 1. 설치

```bash
cd /mnt/c/Creator/It-study/It-study/DevOps/labs/01-single-server
sudo ss -ltnp | grep -E ':(80|8000) '    # 아무것도 안 나와야 한다
sudo apt update
sudo apt install -y nginx postgresql python3-psycopg
curl -I http://localhost                 # Nginx 기본 페이지: 200 OK
```

## 2. DB

앱 전용 OS 사용자와 같은 이름의 DB 사용자를 만든다. PostgreSQL은 socket으로 접속한 OS 사용자 이름을 확인하므로(peer 인증) 비밀번호를 저장할 필요가 없다.

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin notes
sudo -u postgres createuser notes
sudo -u postgres createdb -O notes notes
sudo -u notes psql notes < schema.sql
```

확인:

```bash
sudo -u notes psql notes -c 'SELECT current_user'   # notes
psql notes -c 'SELECT 1'                            # 실패해야 정상: 내 계정은 DB 사용자가 아니다
```

`could not change directory` 경고가 나오면 무시해도 된다. `notes` 사용자가 현재 폴더를 읽을 권한이 없다는 뜻이다.

## 3. 앱을 손으로 실행

```bash
sudo install -D -m 644 app.py /opt/notes-api/app.py
sudo -u notes python3 /opt/notes-api/app.py
```

터미널을 하나 더 열어 확인한다.

```bash
curl http://localhost:8000/health    # {"status": "ok"}
```

첫 터미널에서 `Ctrl+C`를 누르고 다시 `curl`을 해 본다. 터미널을 닫으면 서비스도 끝난다. 이 문제를 다음 절에서 푼다.

## 4. systemd에 맡기기

```bash
sudo install -m 644 notes-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now notes-api
systemctl status notes-api
curl http://localhost:8000/health
```

[notes-api.service](notes-api.service)에서 찾아볼 것: 어떤 줄이 자동 복구를, 어떤 줄이 부팅 시 자동 시작을 담당하는가?

## 5. Nginx를 앞에 두기

```bash
sudo install -m 644 nginx-notes.conf /etc/nginx/sites-available/notes
sudo ln -s /etc/nginx/sites-available/notes /etc/nginx/sites-enabled/notes
sudo rm /etc/nginx/sites-enabled/default    # 링크만 지운다. 원본은 sites-available에 남는다
sudo nginx -t && sudo systemctl reload nginx
bash check.sh
```

직접 써 보기:

```bash
curl -d '{"body":"첫 메모"}' http://localhost/notes
curl http://localhost/notes
```

Windows 브라우저에서도 `http://localhost/notes`를 열어 본다.

## 6. 네트워크 경계 확인

```bash
sudo ss -ltnp | grep -E ':(80|8000|5432) '
```

`0.0.0.0`은 모든 주소에서, `127.0.0.1`은 서버 안에서만 접속을 받는다는 뜻이다. 80번만 `0.0.0.0`이어야 한다.

```bash
ip=$(hostname -I | cut -d' ' -f1)
curl http://$ip/health         # 성공
curl http://$ip:8000/health    # 연결 거부
```

## 7. 장애 실험

실행 전에 "예상" 칸을 먼저 채운다.

| 실험 | 명령 | 예상 | 실제 |
|---|---|---|---|
| A. 앱 강제 종료 | `sudo systemctl kill -s SIGKILL notes-api` | | |
| B. 앱 정상 중지 | `sudo systemctl stop notes-api` | | |
| C. DB 중지 | `sudo systemctl stop postgresql@16-main` | | |

실험마다 바로 한 번, 5초 뒤에 한 번 확인한다.

```bash
curl -i http://localhost/health
sudo journalctl -u notes-api -n 20 --no-pager
sudo tail -n 5 /var/log/nginx/error.log
```

B와 C는 다음 실험 전에 복구한다.

```bash
sudo systemctl start notes-api
sudo systemctl start postgresql@16-main
```

> `sudo systemctl stop postgresql`도 DB를 멈추지만, 실제 DB가 내려가기 전에 명령이 먼저 끝난다. 그래서 바로 확인하면 아직 200이 나올 수 있다.

<details>
<summary>결과 (실험 후에 펼치기)</summary>

- **A:** 잠깐 502가 나온 뒤 약 2초 후 200. systemd가 다시 시작한다. `systemctl show -p NRestarts notes-api`로 횟수를 본다.
- **B:** 계속 502. 사람이 멈춘 것은 `Restart=always`여도 되살리지 않는다.
- **C:** 503. 앱은 살아 있고 DB만 없다. DB를 켜면 앱을 다시 시작하지 않아도 회복된다.

502는 Nginx가 앱에 연결하지 못했다는 뜻이고, 이 앱의 503은 앱이 DB를 쓰지 못했다는 뜻이다. 상태 코드만으로 어느 구간이 끊겼는지 좁힐 수 있다.

</details>

## 8. 백업과 복원

복원해 보지 않은 백업은 백업이라고 믿을 수 없다.

```bash
sudo -u notes pg_dump -Fc notes > ~/notes.dump
ls -l ~/notes.dump                              # 0바이트가 아닌지 확인

sudo -u notes psql notes -c 'DROP TABLE notes'  # 실습용 사고
curl http://localhost/notes                     # 503
curl http://localhost/health                    # 200! 왜일까?

sudo -u notes pg_restore -d notes < ~/notes.dump
curl http://localhost/notes                     # 메모가 돌아온다
```

생각할 것: 백업 파일이 DB와 같은 서버에 있다. 디스크가 고장 나면 어떻게 되는가? 백업 이후에 쓴 메모는?

## 9. 재부팅

PowerShell에서 Ubuntu만 종료했다가 다시 연다. 이 Ubuntu에서 돌던 다른 작업도 함께 끝나니 먼저 저장한다.

```powershell
wsl --terminate Ubuntu-24.04
wsl -d Ubuntu-24.04
```

```bash
cd /mnt/c/Creator/It-study/It-study/DevOps/labs/01-single-server
bash check.sh
```

## 10. 기록

이 폴더에 `notes.md`를 만들어 남긴다.

```markdown
## 구성도
(요청 흐름, 포트, 외부 공개 범위)

## ADR: 앱을 127.0.0.1에만 열고 Nginx를 앞에 둔다
- 상황:
- 결정:
- 포기한 것:

## 장애 실험
(7번 표)

## 이 구조의 한계
```

마지막 항목의 힌트: 이 서버가 꺼지면? 앱을 새 버전으로 바꾸는 동안에는? 다른 PC에 똑같이 만들려면 명령을 몇 개 쳐야 하는가? 마지막 질문이 2단계(컨테이너)의 출발점이다.

## 막힐 때

앞에서부터 한 구간씩 확인한다.

| 증상 | 확인 |
|---|---|
| 80번 연결 거부 | `systemctl status nginx`, `sudo nginx -t` |
| Nginx 기본 페이지나 404 HTML | `ls -l /etc/nginx/sites-enabled/`, reload 여부 |
| 502 | `systemctl status notes-api`, `curl http://localhost:8000/health` |
| 503 | `sudo journalctl -u notes-api -n 20`, `systemctl status postgresql@16-main` |

## 정리

2단계에서 비교할 수 있으니 바로 지울 필요는 없다. 80번 포트만 비우려면 `sudo systemctl disable --now nginx`로 충분하다.

완전히 지우기 (**메모 데이터가 사라진다**):

```bash
sudo systemctl disable --now notes-api
sudo rm /etc/systemd/system/notes-api.service
sudo rm /etc/nginx/sites-enabled/notes /etc/nginx/sites-available/notes
sudo rm -r /opt/notes-api
sudo systemctl daemon-reload
sudo systemctl reload nginx
sudo -u postgres dropdb notes
sudo -u postgres dropuser notes
sudo userdel notes
```

## 이번에 뺀 것

HTTPS, 방화벽, 백업 자동화, 연결 pool은 넣지 않았다. 로컬 실습에서는 연결 구조를 이해하는 것이 먼저다. 인터넷에 공개하는 서버라면 HTTPS, 방화벽, 백업 자동화가 필요하다.
