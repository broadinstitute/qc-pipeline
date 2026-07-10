FROM python:3.11-slim
WORKDIR /qc
COPY requirements.txt /qc/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY orchestrator /qc/orchestrator
ENV PYTHONPATH=/qc
ENTRYPOINT ["python", "-m", "orchestrator.run_pipeline"]
