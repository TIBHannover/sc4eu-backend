FROM python:3.14-trixie
LABEL maintainer="Vitalis Wiens <Vitalis.Wiens@tib.eu>"

ENV PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt /app

# Install requirements
RUN \
  pip install --upgrade pip && \
  pip install --no-cache -r requirements.txt && \
  rm -rf ~/.cache/

# Add the rest of the code to the app folder
COPY . /app

EXPOSE 5050

# Apply the migrations to the database and run the application
CMD alembic --config _migrations/alembic.ini upgrade head && \
    exec python app_fastapi_factory.py
