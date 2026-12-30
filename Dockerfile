
#FROM python:3.8-slim-buster
#FROM python:3.11.4-slim-bookworm
FROM selenium/standalone-chrome:latest
USER root

RUN apt-get -y update -qq
RUN apt-get install -yq --no-install-recommends build-essential default-libmysqlclient-dev awscli cron curl unzip python3 python3-pip




COPY requirements.txt requirements.txt
RUN pip3 install -r requirements.txt
COPY . .
COPY cron /etc/cron.d/update-cron
RUN chmod 0644 /etc/cron.d/update-cron
RUN crontab /etc/cron.d/update-cron
RUN chmod 777 .
RUN chmod 777 database.db
RUN chown seluser:root database.db
RUN chown seluser:root .
USER seluser

CMD ["python3", "-m" , "flask", "--app", "main", "run", "--host=0.0.0.0", "--port=80"]
