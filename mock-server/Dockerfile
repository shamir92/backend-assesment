FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN addgroup --system app \
    && adduser --system --ingroup app --home /home/app app \
    && mkdir -p /home/app/.cache \
    && chown -R app:app /home/app

ENV HOME=/home/app \
    XDG_CACHE_HOME=/home/app/.cache

COPY --chown=app:app . .

USER app

EXPOSE 5000

CMD ["python", "app.py"]
