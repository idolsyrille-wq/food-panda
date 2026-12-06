from django.core.management.base import BaseCommand
from panda.models import *

DATA = {
 'Burgers': ('🍔', [('Burger Hub', 'Quezon City', '4.7', 25, [('Cheeseburger', 120, '🍔'), ('Double Bacon Burger', 195, '🍔'), ('Fries', 70, '🍟')])]),
 'Pizza': ('🍕', [('Pizza Corner', 'Davao City', '4.6', 35, [('Pepperoni Pizza', 349, '🍕'), ('Hawaiian Pizza', 329, '🍕')])]),
 'Filipino': ('🍛', [('Lola\'s Kitchen', 'Davao City', '4.9', 30, [('Chicken Adobo Meal', 130, '🍛'), ('Sinigang na Baboy', 180, '🍲'), ('Pancit Canton', 110, '🍜')])]),
 'Chicken': ('🍗', [('Crispy Chicken Co.', 'Manila', '4.5', 28, [('Fried Chicken 2pc', 160, '🍗'), ('Chicken Wings 6pc', 210, '🍗')])]),
 'Drinks': ('🧋', [('Milk Tea House', 'Davao City', '4.8', 20, [('Wintermelon Milk Tea', 95, '🧋'), ('Iced Coffee', 85, '☕')])]),
 'Dessert': ('🍰', [('Sweet Spot', 'Cebu City', '4.7', 30, [('Halo-Halo', 99, '🍧'), ('Leche Flan', 75, '🍮')])]),
}
class Command(BaseCommand):
    def handle(self, *a, **k):
        for c, d, m in [('FIRST50', 50, 200), ('FREESHIP', 49, 300), ('PANDA20', 20, 100)]:
            Voucher.objects.get_or_create(code=c, defaults={'discount': d, 'min_spend': m})
        if Restaurant.objects.exists(): return self.stdout.write('Already seeded.')
        for cat, (em, rests) in DATA.items():
            c = Category.objects.create(name=cat)
            for name, loc, rt, mins, items in rests:
                r = Restaurant.objects.create(name=name, category=c, emoji=em, location=loc, rating=rt, minutes=mins)
                for n, p, e in items:
                    MenuItem.objects.create(restaurant=r, name=n, price=p, emoji=e, description=f'{n} from {name}. Freshly made and delivered hot.')
        self.stdout.write('Seeded!')
