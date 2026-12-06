from django.db import models
from django.contrib.auth.models import User

class Category(models.Model):
    name = models.CharField(max_length=40)
    def __str__(self): return self.name

class Restaurant(models.Model):
    name = models.CharField(max_length=80)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    emoji = models.CharField(max_length=4, default='🍔')
    image = models.ImageField(upload_to='restaurants/', blank=True)
    location = models.CharField(max_length=80)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.5)
    minutes = models.PositiveIntegerField(default=30)
    def __str__(self): return self.name

class MenuItem(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField()
    emoji = models.CharField(max_length=4, default='🍔')
    image = models.ImageField(upload_to='food/', blank=True)
    def __str__(self): return self.name

class Order(models.Model):
    STATUS = [('preparing', 'Preparing'), ('delivering', 'On the way'), ('delivered', 'Delivered'), ('cancelled', 'Cancelled')]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    address = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    note = models.CharField(max_length=200, blank=True)
    total = models.PositiveIntegerField()
    discount = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=12, choices=STATUS, default='preparing')
    created = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ['-created']

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='lines')
    name = models.CharField(max_length=80)
    price = models.PositiveIntegerField()
    qty = models.PositiveIntegerField()

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True)

class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=30)
    address = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)

class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    item = models.ForeignKey(MenuItem, null=True, blank=True, on_delete=models.CASCADE)
    restaurant = models.ForeignKey(Restaurant, null=True, blank=True, on_delete=models.CASCADE)

class Voucher(models.Model):
    code = models.CharField(max_length=20, unique=True)
    discount = models.PositiveIntegerField()
    min_spend = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    def __str__(self): return self.code

class Review(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='review')
    rating = models.PositiveSmallIntegerField()
    comment = models.CharField(max_length=300, blank=True)
