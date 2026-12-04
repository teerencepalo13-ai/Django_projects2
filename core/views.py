import json
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Prefetch, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Category, Order, OrderItem, Product


@staff_member_required
@require_POST
def update_order_status(request, order_id):
    """Update the fulfillment status of an order from the staff dashboard or sales log."""
    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get('status', '').strip()
    allowed_statuses = ['Pending', 'Preparing', 'Out for Delivery', 'Completed', 'Cancelled']

    if new_status not in allowed_statuses:
        messages.error(request, 'Invalid order status selected.')
        return redirect(request.META.get('HTTP_REFERER', 'dashboard'))

    order.status = new_status
    order.save()
    messages.success(request, f'Order #{order.id} status updated to {order.status}.')
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


@login_required
def dashboard_view(request):
    """Comprehensive Dashboard View."""
    today = timezone.now().date()
    start_of_month = today.replace(day=1)

    todays_sales = Order.objects.filter(
        created_at__date=today, status='Completed'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    monthly_sales = Order.objects.filter(
        created_at__date__gte=start_of_month, status='Completed'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    todays_orders_count = Order.objects.filter(created_at__date=today).count()

    low_stock_items = Product.objects.filter(
        stock_quantity__lte=F('low_stock_threshold')
    )

    pos_products = Product.objects.filter(is_active=True)
    categories = Category.objects.all()
    recent_orders = Order.objects.order_by('-created_at')[:5]

    context = {
        'todays_sales': todays_sales,
        'monthly_sales': monthly_sales,
        'todays_orders_count': todays_orders_count,
        'low_stock_count': low_stock_items.count(),
        'low_stock_items': low_stock_items,
        'recent_orders': recent_orders,
        'pos_products': pos_products,
        'categories': categories,
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def create_pos_order(request):
    """Process real-time orders from the Dashboard POS modal."""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            customer_name = data.get('customer_name', 'Walk-in Customer')
            cart = data.get('cart', [])

            if not cart:
                return JsonResponse({'success': False, 'error': 'Cart is empty'}, status=400)

            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user,
                    customer_name=customer_name,
                    total_amount=0,
                    status='Completed',
                )

                total_price = 0

                for item in cart:
                    product = get_object_or_404(Product, id=item['id'])
                    quantity = int(item['quantity'])

                    if quantity <= 0:
                        raise ValueError('Quantity must be greater than zero')

                    if product.stock_quantity < quantity:
                        order.delete()
                        return JsonResponse(
                            {'success': False, 'error': f'Not enough stock for {product.name}'},
                            status=400,
                        )

                    product.stock_quantity -= quantity
                    product.save()

                    subtotal = product.price * quantity
                    total_price += subtotal

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        unit_price=product.price,
                        subtotal=subtotal,
                    )

                order.total_amount = total_price
                order.save()

            return JsonResponse({'success': True, 'order_id': order.id})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

    return JsonResponse({'success': False, 'error': 'Invalid request method'}, status=400)


@login_required
def inventory_view(request):
    products = Product.objects.all().select_related('category').order_by('id')
    categories = Category.objects.all().order_by('id')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_product':
            name = request.POST.get('name', '').strip()
            category_id = request.POST.get('category')
            price = request.POST.get('price')
            stock = request.POST.get('stock_quantity', request.POST.get('stock', 0))
            threshold = request.POST.get('threshold', 10)
            image_url = request.POST.get('image_url', '').strip()
            description = request.POST.get('description', '').strip()

            category = get_object_or_404(Category, id=category_id)
            Product.objects.create(
                name=name,
                category=category,
                price=price,
                stock_quantity=stock,
                low_stock_threshold=threshold,
                image_url=image_url or None,
                description=description or None,
            )
            messages.success(request, f'Added "{name}" to inventory.')
            return redirect('inventory')

        elif action == 'update_stock':
            product_id = request.POST.get('product_id')
            new_stock = request.POST.get('stock_quantity')
            product = get_object_or_404(Product, id=product_id)
            product.stock_quantity = new_stock
            product.save()
            messages.success(request, f'Updated stock for "{product.name}".')
            return redirect('inventory')

    return render(
        request,
        'core/inventory.html',
        {'products': products, 'categories': categories},
    )


@staff_member_required
@require_POST
def add_product(request):
    """Create a new product from the Add Product modal in inventory.html."""
    name = request.POST.get('name', '').strip()
    category_id = request.POST.get('category')
    price = request.POST.get('price')
    stock_quantity = request.POST.get('stock_quantity', 0)
    image_url = request.POST.get('image_url', '').strip()
    description = request.POST.get('description', '').strip()

    if not name or not category_id or price is None:
        messages.error(request, 'Please provide product name, category, and price.')
        return redirect('inventory')

    category = get_object_or_404(Category, id=category_id)
    Product.objects.create(
        name=name,
        category=category,
        price=price,
        stock_quantity=int(stock_quantity),
        image_url=image_url or None,
        description=description or None,
    )
    messages.success(request, f'Added "{name}" to inventory.')
    return redirect('inventory')


@staff_member_required
@require_POST
def edit_product(request, product_id):
    """Update an existing product from the Edit Product modal in inventory.html."""
    product = get_object_or_404(Product, id=product_id)
    name = request.POST.get('name', product.name).strip()
    category_id = request.POST.get('category')
    price = request.POST.get('price', product.price)
    stock_quantity = request.POST.get('stock_quantity', product.stock_quantity)
    image_url = request.POST.get('image_url', '').strip()
    description = request.POST.get('description', '').strip()

    product.name = name
    if category_id:
        product.category = get_object_or_404(Category, id=category_id)
    product.price = price
    product.stock_quantity = int(stock_quantity)
    product.image_url = image_url or None
    product.description = description or None
    product.save()

    messages.success(request, f'Updated "{product.name}".')
    return redirect('inventory')


@staff_member_required
@require_POST
def delete_product(request, product_id):
    """Delete a product from inventory.html."""
    product = get_object_or_404(Product, id=product_id)
    product_name = product.name
    product.delete()
    messages.success(request, f'Deleted "{product_name}" from inventory.')
    return redirect('inventory')


def _build_sales_context(request):
    orders = Order.objects.all().order_by('-created_at').prefetch_related('items__product')
    date_filter = request.GET.get('date')
    if date_filter:
        orders = orders.filter(created_at__date=date_filter)

    total_sales = (
        orders.exclude(status='Cancelled').aggregate(total=Sum('total_amount'))['total'] or 0
    )
    total_revenue = (
        orders.filter(status='Completed').aggregate(total=Sum('total_amount'))['total'] or 0
    )
    return {
        'orders': orders,
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'selected_date': date_filter,
    }


@login_required
def sales_view(request):
    return render(request, 'core/sales.html', _build_sales_context(request))


@login_required
def sales_log_view(request):
    """Render the sales log page mapped to URL name 'sales_log'."""
    return render(request, 'core/sales.html', _build_sales_context(request))


def customer_menu_view(request):
    categories = Category.objects.prefetch_related(
        Prefetch(
            'products',
            queryset=Product.objects.filter(is_active=True).order_by('id'),
        )
    ).order_by('id')

    coffee_items = Product.objects.filter(category__name__iexact='Coffee', is_active=True)
    non_coffee_items = Product.objects.filter(category__name__iexact='Non-Coffee', is_active=True)
    snack_items = Product.objects.filter(category__name__iexact='Snacks', is_active=True)

    context = {
        'categories': categories,
        'coffee_items': coffee_items,
        'non_coffee_items': non_coffee_items,
        'snack_items': snack_items,
    }
    return render(request, 'core/menu.html', context)


def buy_product(request, product_id):
    """Place an order from the customer menu after entering delivery details."""
    if request.method != 'POST':
        return redirect('menu')

    customer_name = request.POST.get('customer_name', '').strip()
    phone_number = request.POST.get('phone_number', '').strip()
    delivery_address = request.POST.get('delivery_address', '').strip()

    if not customer_name or not phone_number or not delivery_address:
        messages.error(request, 'Please fill in your name, phone number, and delivery address.')
        return redirect('menu')

    with transaction.atomic():
        product = get_object_or_404(
            Product.objects.select_for_update(), id=product_id, is_active=True
        )

        if product.stock_quantity <= 0:
            messages.error(request, f'{product.name} is out of stock.')
            return redirect('menu')

        product.stock_quantity -= 1
        product.save()

        formatted_customer = f'{customer_name} ({phone_number}) - {delivery_address}'

        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            customer_name=formatted_customer,
            total_amount=product.price,
            status='Completed',
        )

        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=1,
            unit_price=product.price,
            subtotal=product.price,
        )

    messages.success(
        request,
        f'Order placed for {product.name} (₱{product.price:.2f}) — delivering to {delivery_address}.',
    )
    return redirect('menu')


def cart_add(request, product_id):
    """Add a single unit of a product to the session cart."""
    if request.method != 'POST':
        return redirect('menu')

    product = get_object_or_404(Product, id=product_id, is_active=True)

    if product.stock_quantity <= 0:
        messages.error(request, f'{product.name} is out of stock.')
        return redirect('menu')

    cart = request.session.get('cart', {})
    key = str(product.id)
    current_qty = cart.get(key, {}).get('quantity', 0)

    if current_qty + 1 > product.stock_quantity:
        messages.error(request, f'Only {product.stock_quantity} left for {product.name}.')
        return redirect('menu')

    if key in cart:
        cart[key]['quantity'] += 1
    else:
        cart[key] = {
            'name': product.name,
            'price': float(product.price),
            'quantity': 1,
        }

    request.session['cart'] = cart
    request.session['last_added_id'] = key
    request.session.modified = True
    messages.success(request, f'Added {product.name} to your cart.')
    return redirect('menu')


def cart_remove(request, product_id):
    """Decrement quantity by 1 (or remove completely if remove_all is set)."""
    if request.method != 'POST':
        return redirect('menu')

    cart = request.session.get('cart', {})
    key = str(product_id)

    if key in cart:
        remove_all = request.POST.get('remove_all') == '1'
        if remove_all or cart[key]['quantity'] <= 1:
            removed_name = cart[key]['name']
            del cart[key]
            messages.info(request, f'Removed {removed_name} from your cart.')
        else:
            cart[key]['quantity'] -= 1
            messages.info(request, f'Reduced {cart[key]["name"]} quantity by 1.')

        request.session['cart'] = cart
        request.session.modified = True

    return redirect('menu')


def cart_undo_last(request):
    """Undo the most recent item added to the cart."""
    if request.method != 'POST':
        return redirect('menu')

    cart = request.session.get('cart', {})
    last_key = request.session.get('last_added_id')

    if last_key and last_key in cart:
        item_name = cart[last_key]['name']
        if cart[last_key]['quantity'] > 1:
            cart[last_key]['quantity'] -= 1
        else:
            del cart[last_key]
        request.session['cart'] = cart
        request.session['last_added_id'] = None
        request.session.modified = True
        messages.info(request, f'Undid adding {item_name}.')
    else:
        messages.info(request, 'Nothing to undo in your cart.')

    return redirect('menu')


def place_cart_order(request):
    """Place one combined order for all items currently in the session cart."""
    if request.method != 'POST':
        return redirect('menu')

    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'Your cart is empty. Add coffee or snacks first.')
        return redirect('menu')

    customer_name = request.POST.get('customer_name', '').strip()
    phone_number = request.POST.get('phone_number', '').strip()
    delivery_address = request.POST.get('delivery_address', '').strip()

    if not customer_name or not phone_number or not delivery_address:
        messages.error(request, 'Please fill in your name, phone number, and delivery address.')
        return redirect('menu')

    with transaction.atomic():
        total_amount = 0
        items_to_create = []

        for product_id_str, item_data in cart.items():
            product = get_object_or_404(
                Product.objects.select_for_update(),
                id=int(product_id_str),
                is_active=True,
            )
            quantity = int(item_data.get('quantity', 1))

            if quantity <= 0:
                continue

            if product.stock_quantity < quantity:
                messages.error(
                    request,
                    f'Not enough stock for {product.name} ({product.stock_quantity} available).',
                )
                return redirect('menu')

            product.stock_quantity -= quantity
            product.save()

            subtotal = product.price * quantity
            total_amount += subtotal
            items_to_create.append((product, quantity, product.price, subtotal))

        if not items_to_create:
            messages.error(request, 'Your cart has no valid items.')
            return redirect('menu')

        formatted_customer = f'{customer_name} ({phone_number}) - {delivery_address}'

        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            customer_name=formatted_customer,
            total_amount=total_amount,
            status='Completed',
        )

        for product, quantity, unit_price, subtotal in items_to_create:
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                unit_price=unit_price,
                subtotal=subtotal,
            )

    request.session['cart'] = {}
    request.session.modified = True
    messages.success(
        request,
        f'Order #{order.id} placed for ₱{total_amount:.2f} — delivering to {delivery_address}.',
    )
    return redirect('menu')