# RentIx-Backend
only for backend
    ⚙️ Example commands
🏃 Run Django app

   Build and run:

     docker run -e APP_MODE=django -p 8000:8000 rentix-app

🤖 Run the bot

   Build and run:

    docker run -e APP_MODE=bot rentix-app


🏃 Run both Django + bot (default):

    docker build -t rentix-app .
    docker run -p 8000:8000 rentix-app
