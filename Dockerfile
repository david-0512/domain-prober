# 使用官方 Python 3.11
FROM python:3.14.2-trixie

# 设置工作目录
WORKDIR /app

# 复制项目文件
COPY ./dns_prober ./dns_prober
COPY config.yaml .

# 安装依赖
RUN pip install --no-cache-dir -r dns_prober/requirements.txt

# 暴露 Prometheus 端口
EXPOSE 9223

# 默认启动命令
CMD ["python3", "-m", "dns_prober"]