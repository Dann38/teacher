FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 2100

CMD flask run --host=0.0.0.0 --port=${CORE_PORT:-2100}
