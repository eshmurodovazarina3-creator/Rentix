# Use Python base image
FROM python:3.11-slim

# Set work directory
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project
COPY . .

# Expose Django port
EXPOSE 8000

# Environment variable to control what to run
# Options: django / bot / both
ENV APP_MODE=both

# Start based on the mode
CMD if [ "$APP_MODE" = "django" ]; then \
        python RentIx/manage.py runserver 0.0.0.0:8000; \
    elif [ "$APP_MODE" = "bot" ]; then \
        python bot/main.py; \
    else \
        # Run both Django and the bot at once
        python RentIx/manage.py runserver 0.0.0.0:8000 & \
        python bot/main.py; \
    fi



#    ⚙️ Example commands
#🏃 Run Django app
#
#   Build and run:
#
#   docker run -e APP_MODE=django -p 8000:8000 rentix-app
#
#🤖 Run the bot
#
#   Build and run:
#
#   docker run -e APP_MODE=bot rentix-app
#
#
#🏃 Run both Django + bot (default)
#   docker build -t rentix-app .
#   docker run -p 8000:8000 rentix-app
