# 실습용 Git 서버 이미지. alpine/git 이미지에는 git daemon이 없다
# root로 돈다. kind의 PVC(local-path)는 root 소유라 다른 사용자는 저장소를 만들 수 없다
FROM alpine:3.23
RUN apk add --no-cache git-daemon
