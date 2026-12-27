FROM python:3.12-slim
WORKDIR /app
# 의존성을 먼저 설치하면 app.py만 바뀌었을 때 이 층은 캐시를 쓴다
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
# 이미지마다 버전을 새긴다
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION
USER nobody
# -u: 로그를 버퍼에 쌓지 않고 바로 내보낸다
CMD ["python", "-u", "app.py"]
