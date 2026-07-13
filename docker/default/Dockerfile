FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /qc
COPY requirements.txt /qc/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY orchestrator /qc/orchestrator
ENV PYTHONPATH=/qc
ENTRYPOINT ["python", "-m", "orchestrator.aws_wrapper"]
