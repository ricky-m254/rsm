from __future__ import annotations

from decimal import Decimal

from django.db.models import F

from school.models import (
    Expense,
    StoreCategory,
    StoreItem,
    StoreOrderItem,
    StoreOrderRequest,
    StoreSupplier,
    StoreTransaction,
)


class DjangoStoreRepository:
    def list_categories(
        self,
        *,
        item_type: str | None = None,
        is_active: bool | None = None,
    ):
        queryset = StoreCategory.objects.all()
        if item_type:
            queryset = queryset.filter(item_type=item_type.upper())
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)
        return queryset.order_by("name")

    def list_suppliers(self, *, is_active: bool | None = None, search: str | None = None):
        queryset = StoreSupplier.objects.all()
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset.order_by("name")

    def list_items(
        self,
        *,
        item_type: str | None = None,
        low_stock: bool = False,
        is_active: bool | None = None,
        search: str | None = None,
    ):
        queryset = StoreItem.objects.select_related("category").all()
        if item_type and item_type.upper() != "ALL":
            queryset = queryset.filter(item_type=item_type.upper())
        if low_stock:
            queryset = queryset.filter(current_stock__lte=F("reorder_level"))
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset.order_by("name")

    def list_transactions(
        self,
        *,
        item_id: str | None = None,
        transaction_type: str | None = None,
        department: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ):
        queryset = StoreTransaction.objects.select_related("item", "performed_by").all()
        if item_id:
            queryset = queryset.filter(item_id=item_id)
        if transaction_type:
            queryset = queryset.filter(transaction_type=transaction_type.upper())
        if department:
            queryset = queryset.filter(department__icontains=department)
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        return queryset.order_by("-date", "-created_at")

    def list_orders(self, *, status: str | None = None, send_to: str | None = None):
        queryset = (
            StoreOrderRequest.objects.select_related("requested_by", "reviewed_by")
            .prefetch_related("items__item")
            .all()
        )
        if status:
            queryset = queryset.filter(status=status.upper())
        if send_to:
            queryset = queryset.filter(send_to__in=[send_to.upper(), "BOTH"])
        return queryset.order_by("-created_at")

    def find_order(self, order_id: int):
        return (
            StoreOrderRequest.objects.select_related("requested_by", "reviewed_by")
            .prefetch_related("items__item")
            .filter(id=order_id)
            .first()
        )

    def find_order_item(self, order_item_id: int):
        return StoreOrderItem.objects.filter(id=order_item_id).first()

    def find_item_name(self, item_id: int | None) -> str:
        if not item_id:
            return ""
        return (
            StoreItem.objects.filter(id=item_id).values_list("name", flat=True).first() or ""
        )

    def create_order_item(
        self,
        *,
        order,
        item_id: int | None,
        item_name: str,
        unit: str,
        quantity_requested,
        notes: str,
    ):
        return StoreOrderItem.objects.create(
            order=order,
            item_id=item_id,
            item_name=item_name,
            unit=unit,
            quantity_requested=quantity_requested,
            notes=notes,
        )

    def save_order(self, order, update_fields: list[str] | None = None):
        if update_fields:
            order.save(update_fields=update_fields)
        else:
            order.save()
        return order

    def save_order_item(self, order_item, update_fields: list[str] | None = None):
        if update_fields:
            order_item.save(update_fields=update_fields)
        else:
            order_item.save()
        return order_item

    def calculate_order_total(self, order) -> Decimal:
        total = Decimal("0")
        for order_item in order.items.select_related("item").all():
            quantity = order_item.quantity_approved or order_item.quantity_requested or Decimal("0")
            cost_price = order_item.item.cost_price if order_item.item_id and order_item.item else Decimal("0")
            total += quantity * (cost_price or Decimal("0"))
        return total

    def create_expense_for_order(self, *, order, amount, expense_date, description: str):
        return Expense.objects.create(
            category="Store Purchase",
            amount=max(amount, Decimal("0.01")),
            expense_date=expense_date,
            description=description,
            approval_status="Approved",
            vendor="Store Department",
        )

    def build_dashboard_payload(self) -> dict[str, object]:
        low_stock_items = list(
            StoreItem.objects.filter(is_active=True, current_stock__lte=F("reorder_level"))
            .values("id", "name", "current_stock", "reorder_level", "unit", "item_type")[:10]
        )
        recent_transactions = list(
            StoreTransaction.objects.select_related("item")
            .values("id", "transaction_type", "quantity", "date", "item__name", "item__unit", "purpose")
            .order_by("-date", "-created_at")[:10]
        )
        return {
            "total_items": StoreItem.objects.filter(is_active=True).count(),
            "low_stock_count": len(low_stock_items),
            "low_stock_items": low_stock_items,
            "pending_orders": StoreOrderRequest.objects.filter(status="PENDING").count(),
            "total_categories": StoreCategory.objects.filter(is_active=True).count(),
            "recent_transactions": recent_transactions,
        }

    def build_module_summary(self) -> dict[str, int]:
        return {
            "total_items": StoreItem.objects.filter(is_active=True).count(),
            "low_stock": StoreItem.objects.filter(
                is_active=True,
                current_stock__lte=F("reorder_level"),
            ).count(),
            "pending_orders": StoreOrderRequest.objects.filter(status="PENDING").count(),
        }
