FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git wget unzip \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /qc
COPY requirements.txt /qc/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY orchestrator /qc/orchestrator
ENV PYTHONPATH=/qc

# plink2 alpha7, pinned per https://www.cog-genomics.org/plink/2.0/
# Generic Linux 64-bit x86_64 build: runs on any Intel or AMD EC2 instance
# (not Graviton/arm64). Once the target instance family is locked in, swap
# for the vendor-specific AVX2 build (plink2_linux_avx2_* for Intel,
# plink2_linux_amd_avx2_* for AMD) for better performance.
RUN wget -qO /tmp/plink2.zip https://s3.amazonaws.com/plink2-assets/alpha7/plink2_linux_x86_64_20260504.zip \
    && unzip /tmp/plink2.zip -d /usr/local/bin \
    && rm /tmp/plink2.zip \
    && chmod +x /usr/local/bin/plink2

ENTRYPOINT ["python", "-m", "orchestrator.aws_wrapper"]
