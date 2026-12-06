import re
from pathlib import Path
from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from panda.models import MenuItem, Restaurant

norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())

class Command(BaseCommand):
    help = 'Attach photos from food_images/ (filename = food or restaurant name) to the database.'
    def handle(self, *a, **k):
        folder = Path(settings.BASE_DIR) / 'food_images'
        files = {norm(p.stem): p for p in folder.glob('*') if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp')}
        done = 0
        for obj in list(MenuItem.objects.all()) + list(Restaurant.objects.all()):
            p = files.get(norm(obj.name))
            if p:
                with open(p, 'rb') as f: obj.image.save(p.name, File(f), save=True)
                done += 1; self.stdout.write(f'OK  {obj.name} <- {p.name}')
            else: self.stdout.write(f'--  {obj.name} (no photo)')
        self.stdout.write(f'{done} photos attached.')
