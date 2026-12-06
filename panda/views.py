from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from .models import *

FEE = 49

def cart_lines(request):
    cart = request.session.get('cart', {})
    out = [{'item': i, 'qty': cart[str(i.pk)], 'sub': i.price * cart[str(i.pk)]}
           for i in MenuItem.objects.filter(pk__in=[int(k) for k in cart]).select_related('restaurant')]
    return out, sum(l['sub'] for l in out)

@login_required
def home(request):
    q, c = request.GET.get('q', ''), request.GET.get('cat', '')
    rs = Restaurant.objects.select_related('category')
    if q: rs = rs.filter(Q(name__icontains=q) | Q(items__name__icontains=q)).distinct()
    if c: rs = rs.filter(category_id=c)
    return render(request, 'panda/home.html', {'restaurants': rs, 'cats': Category.objects.all(), 'q': q, 'cat': c})

@login_required
def browse(request):
    q, c = request.GET.get('q', ''), request.GET.get('cat', '')
    its = MenuItem.objects.select_related('restaurant')
    if q: its = its.filter(Q(name__icontains=q) | Q(restaurant__name__icontains=q))
    if c: its = its.filter(restaurant__category_id=c)
    return render(request, 'panda/browse.html', {'items': its, 'cats': Category.objects.all(), 'q': q, 'cat': c})

@login_required
def restaurant(request, pk):
    r = get_object_or_404(Restaurant, pk=pk)
    return render(request, 'panda/restaurant.html', {'r': r, 'items': r.items.all(), 'fav': Favorite.objects.filter(user=request.user, restaurant=r).exists()})

@login_required
def item(request, pk):
    i = get_object_or_404(MenuItem, pk=pk)
    return render(request, 'panda/item.html', {'i': i, 'fav': Favorite.objects.filter(user=request.user, item=i).exists()})

@login_required
@require_POST
def cart_add(request, pk):
    get_object_or_404(MenuItem, pk=pk)
    qty = max(1, int(request.POST.get('qty', 1) or 1))
    cart = request.session.get('cart', {})
    cart[str(pk)] = cart.get(str(pk), 0) + qty
    request.session['cart'] = cart
    return redirect('cart')

@login_required
@require_POST
def cart_update(request, pk, op):
    cart = request.session.get('cart', {})
    k = str(pk)
    if k in cart:
        if op == 'inc': cart[k] += 1
        elif op == 'dec': cart[k] -= 1
        if op == 'del' or cart[k] <= 0: del cart[k]
    request.session['cart'] = cart
    return redirect('cart')





@login_required
def orders(request):
    groups = {'active': ['preparing', 'delivering'], 'delivered': ['delivered'], 'cancelled': ['cancelled']}
    tab = request.GET.get('tab', 'active')
    mine = Order.objects.filter(user=request.user).prefetch_related('lines').select_related('review')
    counts = {k: mine.filter(status__in=v).count() for k, v in groups.items()}
    return render(request, 'panda/orders.html', {'orders': mine.filter(status__in=groups.get(tab, groups['active'])),
                                                  'tab': tab, 'counts': counts})

@login_required
@require_POST
def cancel(request, pk):
    Order.objects.filter(pk=pk, user=request.user, status='preparing').update(status='cancelled')
    return redirect('orders')



def signup(request):
    err = ''
    if request.method == 'POST':
        name, email = request.POST.get('name', '').strip(), request.POST.get('email', '').strip().lower()
        p1, p2 = request.POST.get('p1', ''), request.POST.get('p2', '')
        if not name or not email: err = 'Fill in all fields.'
        elif len(p1) < 6: err = 'Password must be at least 6 characters.'
        elif p1 != p2: err = 'Passwords do not match.'
        elif User.objects.filter(username=email).exists(): err = 'Email already registered.'
        else:
            u = User.objects.create_user(email, email, p1, first_name=name)
            login(request, u)
            return redirect('home')
    return render(request, 'panda/signup.html', {'err': err})

def totals(request):
    ls, sub = cart_lines(request)
    vo = Voucher.objects.filter(code=request.session.get('voucher'), active=True).first()
    disc = min(vo.discount, sub) if vo and ls and sub >= vo.min_spend else 0
    fee = FEE if ls else 0
    return ls, sub, fee, disc, (vo.code if disc else ''), sub + fee - disc

@login_required
def cart(request):
    ls, sub, fee, disc, code, total = totals(request)
    ph = getattr(getattr(request.user, 'profile', None), 'phone', '')
    return render(request, 'panda/cart.html', {'lines': ls, 'sub': sub, 'fee': fee, 'disc': disc, 'code': code, 'total': total,
                  'addrs': request.user.addresses.all(), 'phone': ph})

@login_required
@require_POST
def checkout(request):
    ls, sub, fee, disc, code, total = totals(request)
    address = request.POST.get('address', '').strip()
    if not ls or not address: return redirect('cart')
    o = Order.objects.create(user=request.user, address=address, phone=request.POST.get('phone', ''),
                             note=request.POST.get('note', ''), total=total, discount=disc)
    for l in ls: OrderItem.objects.create(order=o, name=l['item'].name, price=l['item'].price, qty=l['qty'])
    request.session['cart'] = {}; request.session.pop('voucher', None)
    messages.success(request, 'Order placed! 🎉')
    return redirect('orders')

@login_required
def profile(request):
    u = request.user
    return render(request, 'panda/profile.html', {'n': u.order_set.count(), 'nf': u.favorites.count(),
                  'nv': Voucher.objects.filter(active=True).count()})

@login_required
def addresses(request):
    if request.method == 'POST' and request.POST.get('address', '').strip():
        Address.objects.create(user=request.user, label=request.POST.get('label', '') or 'Home',
                               address=request.POST['address'].strip(), phone=request.POST.get('phone', ''))
        return redirect('addresses')
    return render(request, 'panda/addresses.html', {'addrs': request.user.addresses.all()})

@login_required
@require_POST
def address_delete(request, pk):
    request.user.addresses.filter(pk=pk).delete()
    return redirect('addresses')

@login_required
def favorites(request):
    f = request.user.favorites
    return render(request, 'panda/favorites.html', {'items': [x.item for x in f.filter(item__isnull=False).select_related('item__restaurant')],
                  'rests': [x.restaurant for x in f.filter(restaurant__isnull=False).select_related('restaurant__category')]})

@login_required
@require_POST
def fav_toggle(request, kind, pk):
    kw = {'item_id': pk} if kind == 'item' else {'restaurant_id': pk}
    f = Favorite.objects.filter(user=request.user, **kw)
    if f.exists(): f.delete()
    else: Favorite.objects.create(user=request.user, **kw)
    return redirect(request.META.get('HTTP_REFERER', 'favorites'))

@login_required
def vouchers(request):
    return render(request, 'panda/vouchers.html', {'vouchers': Voucher.objects.filter(active=True)})

@login_required
@require_POST
def voucher_apply(request):
    code = request.POST.get('code', '').strip().upper()
    vo = Voucher.objects.filter(code=code, active=True).first()
    _, sub = cart_lines(request)
    if not vo: messages.error(request, 'Invalid voucher code.')
    elif sub < vo.min_spend: messages.error(request, f'Minimum spend for {code} is ₱{vo.min_spend}.')
    else:
        request.session['voucher'] = code
        messages.success(request, f'{code} applied!')
    return redirect('cart')

@login_required
@require_POST
def voucher_remove(request):
    request.session.pop('voucher', None)
    return redirect('cart')

@login_required
def edit_profile(request):
    p, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        request.user.first_name = request.POST.get('name', '').strip() or request.user.first_name
        request.user.save()
        p.phone = request.POST.get('phone', '')
        p.save()
        messages.success(request, 'Profile updated.')
        return redirect('profile')
    return render(request, 'panda/edit_profile.html', {'p': p})

@login_required
def password(request):
    err = ''
    if request.method == 'POST':
        old, n1, n2 = request.POST.get('old', ''), request.POST.get('n1', ''), request.POST.get('n2', '')
        if not request.user.check_password(old): err = 'Current password is wrong.'
        elif len(n1) < 6: err = 'New password must be at least 6 characters.'
        elif n1 != n2: err = 'New passwords do not match.'
        else:
            request.user.set_password(n1); request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, 'Password changed.')
            return redirect('profile')
    return render(request, 'panda/password.html', {'err': err})

@login_required
def help(request):
    return render(request, 'panda/help.html')

@login_required
@require_POST
def review(request, pk):
    o = get_object_or_404(Order, pk=pk, user=request.user, status='delivered')
    r = int(request.POST.get('rating', 0) or 0)
    if 1 <= r <= 5 and not hasattr(o, 'review'):
        Review.objects.create(order=o, rating=r, comment=request.POST.get('comment', '')[:300])
        messages.success(request, 'Thanks for your review! ⭐')
    return redirect('/orders/?tab=delivered')

@login_required
def delete_account(request):
    err = ''
    if request.method == 'POST':
        if request.user.is_staff: err = 'Admin accounts cannot be deleted here.'
        elif not request.user.check_password(request.POST.get('password', '')): err = 'Wrong password.'
        else:
            u = request.user
            logout(request)
            u.delete()
            messages.success(request, 'Your account has been deleted.')
            return redirect('login')
    return render(request, 'panda/delete_account.html', {'err': err})
