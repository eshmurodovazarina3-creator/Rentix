import os
import sys
import subprocess
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = "Run Django development server and Telegram bot together"

    def handle(self, *args, **options):
        # Get absolute paths
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        django_manage = os.path.join(project_root, "manage.py") 
        bot_script = os.path.join(project_root, "bot", "main.py")

        self.stdout.write(self.style.SUCCESS("🚀 Starting Django server and Telegram bot..."))

        # Start both processes
        processes = []
        try:
            # Run Django server
            django_process = subprocess.Popen([sys.executable, django_manage, "runserver"])
            processes.append(django_process)

            # Run Telegram bot
            bot_process = subprocess.Popen([sys.executable, bot_script])
            processes.append(bot_process)

            # Wait for both to finish (blocking)
            for p in processes:
                p.wait()

        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\n🛑 Stopping both processes..."))
            for p in processes:
                p.terminate()
            self.stdout.write(self.style.SUCCESS("✅ Both Django and Bot stopped cleanly."))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error occurred: {e}"))
            for p in processes:
                p.terminate()
