import datetime
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.contrib.auth.models import User
from django.conf import settings


class Genero(models.Model):
    nombre = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Nombre del género",
    )

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


PLATAFORMA_CHOICES = [
    ("PS3", "PS3"),
    ("PS4", "PS4"),
    ("PS5", "PS5"),
]

FORMATO_CHOICES = [
    ("FISICO", "Físico"),
    ("DIGITAL", "Digital"),
]

ESTADO_CHOICES = [
    ("NUEVO", "Nuevo"),
    ("USADO", "Usado"),
]


class Producto(models.Model):
    nombre = models.CharField(
        max_length=150,
        verbose_name="Nombre del juego",
    )

    # Usamos DateField pero solo nos importa el año
    anio_lanzamiento = models.DateField(
        verbose_name="Año de lanzamiento",
        help_text="Fecha aproximada de lanzamiento del juego.",
    )

    plataforma = models.CharField(
        max_length=10,
        choices=PLATAFORMA_CHOICES,
        verbose_name="Plataforma",
    )

    formato = models.CharField(
        max_length=10,
        choices=FORMATO_CHOICES,
        verbose_name="Formato",
    )

    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        verbose_name="Estado",
    )

    generos = models.ManyToManyField(
        Genero,
        blank=True,
        verbose_name="Géneros",
        help_text="Puedes seleccionar uno o varios géneros.",
    )

    descripcion = models.TextField(
        verbose_name="Descripción",
        blank=True,
        help_text="Descripción breve para el cliente.",
    )

    valor = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("1000.00")),
            MaxValueValidator(Decimal("100000000.00")),
        ],
        verbose_name="Precio",
        help_text="Precio de venta en CLP (entre 1.000 y 100.000.000).",
    )

    stock = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(100000)],
        verbose_name="Stock",
        help_text="Cantidad disponible (0 a 100.000).",
    )

    imagen = models.ImageField(
        upload_to="productos/",
        null=True,
        blank=True,
        verbose_name="Imagen del producto",
    )

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]
        # Evita duplicar el mismo juego en la misma plataforma
        constraints = [
            models.UniqueConstraint(
                fields=["nombre", "plataforma", "formato", "estado"],
                name="unique_producto_por_plataforma_formato_estado",
            )
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.plataforma})"

    # ---- Validación de negocio extra (a nivel de modelo) ----
    def clean(self):
        """
        Validaciones adicionales de negocio.
        Se ejecutan al llamar a full_clean() (Django admin y ModelForm).
        """
        super().clean()

        hoy = datetime.date.today()

        # Solo validamos si anio_lanzamiento tiene un valor
        if self.anio_lanzamiento:
            # 1) Año de lanzamiento no puede ser futuro
            if self.anio_lanzamiento > hoy:
                from django.core.exceptions import ValidationError

                raise ValidationError(
                    {
                        "anio_lanzamiento": "El año de lanzamiento no puede ser una fecha futura."
                    }
                )

            # 2) Año de lanzamiento razonable para videojuegos
            if self.anio_lanzamiento.year < 1970:
                from django.core.exceptions import ValidationError

                raise ValidationError(
                    {
                        "anio_lanzamiento": "El año de lanzamiento debe ser 1970 o posterior."
                    }
                )

        # 3) Si el formato es físico, exigir stock > 0 al crear
        if self.formato == "FISICO" and self.stock == 0:
            from django.core.exceptions import ValidationError

            raise ValidationError(
                {"stock": "Para productos físicos, el stock debe ser mayor a 0."}
            )

        # 4) Valor mínimo por lógica de negocio
        if self.valor is not None and self.valor <= 0:
            from django.core.exceptions import ValidationError

            raise ValidationError({"valor": "El precio debe ser mayor a 0."})

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    rut = models.CharField("RUT", max_length=12, blank=True)
    phone = models.CharField("Teléfono", max_length=20, blank=True)
    display_name = models.CharField("Nombre elegido", max_length=150, blank=True)

    def __str__(self) -> str:
        return f"Perfil de {self.user.username}"

class UserAddress(models.Model):
    """
    Dirección de envío asociada a un usuario.
    También se sincroniza en Firestore en users/{user_id}/addresses/{address_id}.
    """
    HOME_TYPE_CHOICES = [
        ("residencial", "Residencial"),
        ("laboral", "Laboral"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses",
    )

    # Parte superior del formulario
    street = models.CharField("Calle y número", max_length=255)
    without_number = models.BooleanField(
        "Mi calle no tiene número", default=False
    )

    region = models.CharField(max_length=100)
    comuna = models.CharField(max_length=100)

    apartment = models.CharField(
        "Departamento (opcional)", max_length=50, blank=True
    )
    extra_instructions = models.CharField(
        "Indicaciones para la entrega (opcional)",
        max_length=255,
        blank=True,
    )

    home_type = models.CharField(
        "Tipo de domicilio",
        max_length=20,
        choices=HOME_TYPE_CHOICES,
        default="residencial",
    )

    contact_name = models.CharField("Nombre y apellido", max_length=150)
    contact_phone = models.CharField("Teléfono", max_length=30)

    is_default = models.BooleanField(
        "Dirección principal", default=False, help_text="Usar por defecto"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Dirección"
        verbose_name_plural = "Direcciones"
        ordering = ["-is_default", "-created_at"]

    def __str__(self):
        return f"{self.street} ({self.comuna}) - {self.user}"