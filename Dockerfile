FROM python:3.13-slim
WORKDIR /app
COPY . /app
ENV CALC_HOST=0.0.0.0
ENV CALC_PUERTO=8000
EXPOSE 8000
CMD ["python", "servidor.py"]