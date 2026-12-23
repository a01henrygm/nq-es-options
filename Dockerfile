# The online copy of Q DATA (for the iPhone app): the same server the computer app runs, collecting its own data. See render.yaml.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY frontend frontend
COPY assets assets
# The password is asked from every device, and the data folder is the service's disk so history survives updates.
ENV HOST=0.0.0.0 PORT=8000 ACCESS_LOCAL_BYPASS=0 NQES_ONLINE=1 NQES_DATA_DIR=/data PYTHONUNBUFFERED=1
CMD ["python", "-m", "backend.main", "--no-browser"]
