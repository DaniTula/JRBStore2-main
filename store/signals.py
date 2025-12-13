import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Producto, UserAddress
from firebase_app import get_db
from django.contrib.auth.models import User


logger = logging.getLogger(__name__)


def producto_to_doc(producto: Producto) -> dict:
    generos = list(producto.generos.values_list("nombre", flat=True))
    fecha_lanzamiento = (
        producto.anio_lanzamiento.isoformat()
        if producto.anio_lanzamiento
        else None
    )
    imagen_url = producto.imagen.url if producto.imagen else None

    return {
        "nombre": producto.nombre,
        "anio_lanzamiento": fecha_lanzamiento,
        "plataforma": producto.plataforma,
        "formato": producto.formato,
        "estado": producto.estado,
        "generos": generos,
        "descripcion": producto.descripcion,
        "valor": float(producto.valor),
        "stock": producto.stock,
        "imagen_url": imagen_url,
        "creado_en": producto.creado_en.isoformat()
        if producto.creado_en
        else None,
        "actualizado_en": producto.actualizado_en.isoformat()
        if producto.actualizado_en
        else None,
    }


@receiver(post_save, sender=Producto)
def sync_producto_firestore(sender, instance: Producto, **kwargs):
    try:
        db = get_db()
        doc_ref = db.collection("productos").document(str(instance.id))
        doc_ref.set(producto_to_doc(instance), merge=True)
    except Exception as e:
        # No rompemos la app, solo dejamos log
        logger.error(
            "Error al sincronizar producto %s con Firebase: %s",
            instance.id,
            str(e),
        )


@receiver(post_delete, sender=Producto)
def delete_producto_firestore(sender, instance: Producto, **kwargs):
    try:
        db = get_db()
        db.collection("productos").document(str(instance.id)).delete()
    except Exception as e:
        logger.error(
            "Error al eliminar producto %s de Firebase: %s",
            instance.id,
            str(e),
        )

@receiver(post_save, sender=User)
def sync_user_to_firestore(sender, instance, created, **kwargs):
    """
    Cada vez que un User se crea o se actualiza, guardamos/actualizamos
    un documento en Firestore.
    """
    db = get_db()
    doc_ref = db.collection("usuarios").document(str(instance.id))

    data = {
        "username": instance.username,
        "email": instance.email or None,
        "first_name": instance.first_name or "",
        "last_name": instance.last_name or "",
        "is_staff": instance.is_staff,
        "is_superuser": instance.is_superuser,
        "is_active": instance.is_active,
        "date_joined": instance.date_joined.isoformat(),
        "last_login": instance.last_login.isoformat() if instance.last_login else None,
    }

    # Si es nuevo o se actualiza, usamos set con merge
    doc_ref.set(data, merge=True)

@receiver(post_save, sender=UserAddress)
def sync_address_to_firestore(sender, instance: UserAddress, **kwargs):
    """
    Guarda/actualiza la dirección en Firestore:
    users/{user_id}/addresses/{address_id}
    """
    db = get_db()
    user_doc = db.collection("users").document(str(instance.user.id))
    addr_doc = user_doc.collection("addresses").document(str(instance.id))

    addr_doc.set(
        {
            "street": instance.street,
            "without_number": instance.without_number,
            "region": instance.region,
            "comuna": instance.comuna,
            "apartment": instance.apartment,
            "extra_instructions": instance.extra_instructions,
            "home_type": instance.home_type,
            "contact_name": instance.contact_name,
            "contact_phone": instance.contact_phone,
            "is_default": instance.is_default,
            "created_at": instance.created_at.isoformat(),
            "updated_at": instance.updated_at.isoformat(),
        },
        merge=True,
    )


@receiver(post_delete, sender=UserAddress)
def delete_address_from_firestore(sender, instance: UserAddress, **kwargs):
    """
    Elimina la dirección de Firestore cuando se borra en Django.
    """
    db = get_db()
    user_doc = db.collection("users").document(str(instance.user.id))
    addr_doc = user_doc.collection("addresses").document(str(instance.id))
    addr_doc.delete()