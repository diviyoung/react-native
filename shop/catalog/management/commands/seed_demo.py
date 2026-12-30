from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.utils import timezone

from catalog.models import Product
from orders.models import Order, OrderItem

User = get_user_model()


class Command(BaseCommand):
    help = "Создаёт администратора, менеджера, покупателя и демо-заказы"

    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(username="admin")
        if created:
            admin.set_password("admin")
            admin.is_staff = True
            admin.is_superuser = True
            admin.save()

        buyer, created_b = User.objects.get_or_create(username="buyer")
        if created_b:
            buyer.set_password("buyer-pass-123")
            buyer.first_name = "Иван"
            buyer.last_name = "Покупатель"
            buyer.save()

        manager, created_m = User.objects.get_or_create(username="manager")
        if created_m:
            manager.set_password("manager-pass-123")
            manager.is_staff = True
            manager.save()
        else:
            manager.is_staff = True
            manager.save()

        # Пользователь для мобильного клиента и сценария Maestro (.maestro/order-flow.yaml)
        student, created_s = User.objects.get_or_create(username="student")
        if created_s:
            student.set_password("Mobile-2026")
            student.first_name = "Студент"
            student.last_name = "Мобильный"
            student.save()

        group, _ = Group.objects.get_or_create(name="Менеджеры")
        group.permissions.add(*Permission.objects.filter(
            content_type__app_label__in=["orders", "catalog"],
            codename__in=["view_order", "change_order", "view_orderitem", "view_product", "change_product"],
        ))
        manager.groups.add(group)

        # Демо-заказы (если их ещё нет)
        products = list(Product.objects.filter(is_active=True))
        if products and not Order.objects.filter(user=buyer).exists():
            plans = [
                (0, Order.Status.NEW, [(products[0], 2), (products[5], 1)]),
                (1, Order.Status.CONFIRMED, [(products[1], 1), (products[8], 2)]),
                (3, Order.Status.DONE, [(products[2], 1), (products[12], 1)]),
                (5, Order.Status.DONE, [(products[6], 3)]),
                (6, Order.Status.CANCELLED, [(products[3], 1)]),
            ]
            for days_ago, status, items in plans:
                order = Order.objects.create(
                    user=buyer,
                    status=status,
                    full_name="Иван Покупатель",
                    phone="+7 913 000-00-00",
                    address="Новосибирск, ул. Ленина, 1",
                    comment="Демо-заказ",
                )
                Order.objects.filter(pk=order.pk).update(
                    created_at=timezone.now() - timedelta(days=days_ago)
                )
                for product, qty in items:
                    OrderItem.objects.create(
                        order=order, product=product, price=product.price, quantity=qty
                    )

        self.stdout.write(self.style.SUCCESS(
            "Администратор: admin / admin. Менеджер: manager / manager-pass-123. "
            "Покупатель: buyer / buyer-pass-123. Студент (мобильный клиент): student / Mobile-2026. "
            f"Заказов: {Order.objects.count()}"
        ))
