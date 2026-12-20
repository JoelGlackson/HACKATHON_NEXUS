"""Atomic transactional inventory ledger service (prevents negative stock & double deduction)."""
from __future__ import annotations

import uuid

from django.db import transaction
from rest_framework.exceptions import ValidationError

from audit.models import AuditLog
from audit.services import log_audit_event

from .models import Inventory, InventoryTransaction


def _ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


@transaction.atomic
def get_locked_inventory(product_id, warehouse_id) -> Inventory:
    inv, _ = Inventory.objects.select_for_update().get_or_create(
        product_id=product_id,
        warehouse_id=warehouse_id,
    )
    return inv


@transaction.atomic
def apply_stock_in(*, product, warehouse, quantity: int, actor, reference_number: str = "", reason: str = "", related_po_id: str = "") -> InventoryTransaction:
    if quantity <= 0:
        raise ValidationError("Stock-in quantity must be positive.")
    inv = get_locked_inventory(product.id, warehouse.id)
    prev = inv.current_stock
    inv.current_stock = prev + quantity
    inv.save(update_fields=["current_stock", "updated_at"])
    tx = InventoryTransaction.objects.create(
        inventory=inv,
        product=product,
        warehouse=warehouse,
        transaction_type=InventoryTransaction.TransactionType.STOCK_IN,
        quantity=quantity,
        previous_stock=prev,
        updated_stock=inv.current_stock,
        reference_number=reference_number or _ref("SIN"),
        related_po_id=str(related_po_id) if related_po_id else "",
        reason=reason or "Stock received",
        performed_by=actor,
    )
    log_audit_event(
        action="inventory.stock_in",
        category=AuditLog.Category.INVENTORY,
        actor=actor,
        resource_type="Inventory",
        resource_id=inv.id,
        summary=f"Stock-in +{quantity} {product.sku} at {warehouse.code}",
        metadata={"previous": prev, "updated": inv.current_stock, "ref": tx.reference_number},
    )
    return tx


@transaction.atomic
def apply_stock_out(*, product, warehouse, quantity: int, actor, reference_number: str = "", reason: str = "", tx_type: str = InventoryTransaction.TransactionType.STOCK_OUT) -> InventoryTransaction:
    if quantity <= 0:
        raise ValidationError("Quantity must be positive.")
    inv = get_locked_inventory(product.id, warehouse.id)
    if inv.available_stock < quantity:
        raise ValidationError(
            f"Insufficient available stock for {product.sku} at {warehouse.code}. "
            f"Available: {inv.available_stock}, Requested: {quantity}."
        )
    prev = inv.current_stock
    inv.current_stock = prev - quantity
    inv.save(update_fields=["current_stock", "updated_at"])
    tx = InventoryTransaction.objects.create(
        inventory=inv,
        product=product,
        warehouse=warehouse,
        transaction_type=tx_type,
        quantity=-quantity,
        previous_stock=prev,
        updated_stock=inv.current_stock,
        reference_number=reference_number or _ref("SOUT"),
        reason=reason or "Stock issued",
        performed_by=actor,
    )
    log_audit_event(
        action=f"inventory.{tx_type}",
        category=AuditLog.Category.INVENTORY,
        actor=actor,
        resource_type="Inventory",
        resource_id=inv.id,
        summary=f"{tx_type} -{quantity} {product.sku} at {warehouse.code}",
        metadata={"previous": prev, "updated": inv.current_stock, "ref": tx.reference_number},
    )
    return tx


@transaction.atomic
def apply_transfer(*, product, from_warehouse, to_warehouse, quantity: int, actor, reason: str = "") -> tuple[InventoryTransaction, InventoryTransaction]:
    if from_warehouse.id == to_warehouse.id:
        raise ValidationError("Source and destination warehouses must be different.")
    if quantity <= 0:
        raise ValidationError("Transfer quantity must be positive.")
    ref = _ref("TRF")
    # Lock in deterministic ID order to avoid deadlocks
    first_id, second_id = sorted([from_warehouse.id, to_warehouse.id], key=str)
    get_locked_inventory(product.id, first_id)
    get_locked_inventory(product.id, second_id)

    src = Inventory.objects.select_for_update().get(product=product, warehouse=from_warehouse)
    dst = Inventory.objects.select_for_update().get(product=product, warehouse=to_warehouse)
    if src.available_stock < quantity:
        raise ValidationError(
            f"Insufficient stock at {from_warehouse.code} for transfer. Available: {src.available_stock}."
        )
    src_prev = src.current_stock
    src.current_stock -= quantity
    src.save(update_fields=["current_stock", "updated_at"])

    dst_prev = dst.current_stock
    dst.current_stock += quantity
    dst.save(update_fields=["current_stock", "updated_at"])

    out_tx = InventoryTransaction.objects.create(
        inventory=src,
        product=product,
        warehouse=from_warehouse,
        transaction_type=InventoryTransaction.TransactionType.TRANSFER_OUT,
        quantity=-quantity,
        previous_stock=src_prev,
        updated_stock=src.current_stock,
        reference_number=ref,
        reason=reason or f"Transferred to {to_warehouse.code}",
        performed_by=actor,
    )
    in_tx = InventoryTransaction.objects.create(
        inventory=dst,
        product=product,
        warehouse=to_warehouse,
        transaction_type=InventoryTransaction.TransactionType.TRANSFER_IN,
        quantity=quantity,
        previous_stock=dst_prev,
        updated_stock=dst.current_stock,
        reference_number=ref,
        reason=reason or f"Transferred from {from_warehouse.code}",
        performed_by=actor,
    )
    log_audit_event(
        action="inventory.transfer",
        category=AuditLog.Category.INVENTORY,
        actor=actor,
        resource_type="Inventory",
        resource_id=src.id,
        summary=f"Transferred {quantity} {product.sku}: {from_warehouse.code} -> {to_warehouse.code}",
        metadata={"ref": ref},
    )
    return out_tx, in_tx


@transaction.atomic
def apply_adjustment(*, product, warehouse, new_stock: int, actor, reason: str = "") -> InventoryTransaction:
    if new_stock < 0:
        raise ValidationError("Adjusted stock cannot be negative.")
    inv = get_locked_inventory(product.id, warehouse.id)
    if new_stock < inv.reserved_stock:
        raise ValidationError(f"Adjusted stock ({new_stock}) cannot be less than reserved stock ({inv.reserved_stock}).")
    prev = inv.current_stock
    delta = new_stock - prev
    inv.current_stock = new_stock
    inv.save(update_fields=["current_stock", "updated_at"])
    tx = InventoryTransaction.objects.create(
        inventory=inv,
        product=product,
        warehouse=warehouse,
        transaction_type=InventoryTransaction.TransactionType.ADJUSTMENT,
        quantity=delta,
        previous_stock=prev,
        updated_stock=new_stock,
        reference_number=_ref("ADJ"),
        reason=reason or "Physical stock audit adjustment",
        performed_by=actor,
    )
    log_audit_event(
        action="inventory.adjustment",
        category=AuditLog.Category.INVENTORY,
        actor=actor,
        resource_type="Inventory",
        resource_id=inv.id,
        summary=f"Adjusted {product.sku} at {warehouse.code}: {prev} -> {new_stock}",
        metadata={"delta": delta, "reason": reason},
    )
    return tx


@transaction.atomic
def reserve_stock_for_order(order, actor) -> None:
    """Reserve available stock across warehouses when an order is created (skips if no stock rows exist yet)."""
    if order.inventory_reserved:
        return
    reserved_any = False
    for item in order.items.select_related("product"):
        candidates = (
            Inventory.objects.select_for_update()
            .filter(product=item.product)
            .order_by("-current_stock")
        )
        if not candidates.exists():
            continue
        remaining = item.quantity
        for inv in candidates:
            if remaining <= 0:
                break
            avail = inv.available_stock
            if avail <= 0:
                continue
            take = min(avail, remaining)
            inv.reserved_stock += take
            inv.save(update_fields=["reserved_stock", "updated_at"])
            InventoryTransaction.objects.create(
                inventory=inv,
                product=item.product,
                warehouse=inv.warehouse,
                transaction_type=InventoryTransaction.TransactionType.RESERVED,
                quantity=take,
                previous_stock=inv.current_stock,
                updated_stock=inv.current_stock,
                reference_number=order.order_number,
                related_order_id=str(order.id),
                reason=f"Reserved for order {order.order_number}",
                performed_by=actor,
            )
            remaining -= take
            reserved_any = True
    if reserved_any:
        order.inventory_reserved = True
        order.save(update_fields=["inventory_reserved", "updated_at"])


@transaction.atomic
def release_stock_for_order(order, actor) -> None:
    if not order.inventory_reserved:
        return
    reservations = InventoryTransaction.objects.filter(
        related_order_id=str(order.id),
        transaction_type=InventoryTransaction.TransactionType.RESERVED,
    )
    for res_tx in reservations:
        inv = Inventory.objects.select_for_update().get(pk=res_tx.inventory_id)
        release_qty = min(inv.reserved_stock, abs(res_tx.quantity))
        if release_qty <= 0:
            continue
        inv.reserved_stock -= release_qty
        inv.save(update_fields=["reserved_stock", "updated_at"])
        InventoryTransaction.objects.create(
            inventory=inv,
            product=inv.product,
            warehouse=inv.warehouse,
            transaction_type=InventoryTransaction.TransactionType.RELEASED,
            quantity=release_qty,
            previous_stock=inv.current_stock,
            updated_stock=inv.current_stock,
            reference_number=order.order_number,
            related_order_id=str(order.id),
            reason=f"Released from cancelled order {order.order_number}",
            performed_by=actor,
        )
    order.inventory_reserved = False
    order.save(update_fields=["inventory_reserved", "updated_at"])
