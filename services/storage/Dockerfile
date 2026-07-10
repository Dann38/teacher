FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x entrypoint.sh
RUN mkdir -p instance uploads

EXPOSE 2103

CMD ["./entrypoint.sh"]
